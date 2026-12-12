#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 mock 商店里的「全部应用」下载到 pstoredownload/ 目录。

流程：
  1. GET /api/device/activate       激活设备（拿 device_key，签名用）
  2. GET /api/device/software       翻完所有分页，汇总 appid 全集（按 appid 去重）
  3. 逐个 GET /api/device/software/detail    拿权威的 size / sha256
  4. 逐个 GET /api/device/software/download  拿下载地址
  5. GET url                        真下载，落盘到 pstoredownload/<appid>__<file>
  6. 校验 size + sha256，写 manifest.json

失败不中断：单个应用失败会记录在 manifest 的 failed 列表里，最后打印汇总。

用法：
    python tools/mock_store/download_all.py
    python tools/mock_store/download_all.py --out pstoredownload --base http://127.0.0.1:8899
"""

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from client_sim import StoreClient  # noqa: E402


def fetch_to(url, dst, device_id, retries=3):
    """下载到 dst，返回 (size, sha256)。带重试与 Range 断点续传。"""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    part = dst + ".part"
    last_err = None
    for attempt in range(1, retries + 1):
        have = os.path.getsize(part) if os.path.exists(part) else 0
        headers = {"X-Device-Id": device_id}
        if have:
            headers["Range"] = "bytes=%d-" % have
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=120) as resp, open(part, "ab") as f:
                while True:
                    chunk = resp.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
            os.replace(part, dst)
            h = hashlib.sha256()
            with open(dst, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
            return os.path.getsize(dst), h.hexdigest()
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            if attempt < retries:
                time.sleep(0.5 * attempt)
    raise RuntimeError("download failed after %d tries: %s" % (retries, last_err))


def collect_all_apps(c, page_size=50):
    """翻完所有分页，返回 appid -> 列表项 的字典。"""
    seen = {}
    page = 1
    while True:
        r = c.list_apps(page=page, page_size=page_size)
        if r.get("code") != 0:
            raise RuntimeError("list failed: %s" % r)
        data = r["data"]
        items = data.get("items") or []
        for it in items:
            seen.setdefault(it["appid"], it)
        total = data.get("total", 0)
        if not items or page * page_size >= total:
            break
        page += 1
    return seen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8899")
    ap.add_argument("--out", default="pstoredownload")
    ap.add_argument("--page-size", type=int, default=50)
    args = ap.parse_args()

    out_root = os.path.abspath(args.out)
    os.makedirs(out_root, exist_ok=True)

    print("[1/3] 连接商店 %s" % args.base)
    c = StoreClient(args.base, verbose=False)
    r = c.activate()
    if r.get("code") != 0:
        print("激活失败: %s" % r)
        return 1
    print("      device_id=%s" % c.device_id)

    print("[2/3] 拉取应用清单（翻页）")
    apps = collect_all_apps(c, args.page_size)
    print("      共 %d 个应用" % len(apps))

    print("[3/3] 逐个下载到 %s" % out_root)
    manifest = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "base": args.base,
        "device_id": c.device_id,
        "count": len(apps),
        "ok": [],
        "failed": [],
    }

    for idx, (appid, item) in enumerate(sorted(apps.items()), 1):
        prefix = "      [%d/%d] %-24s" % (idx, len(apps), appid)
        try:
            d = c.detail(appid)
            if d.get("code") != 0:
                raise RuntimeError("detail: %s" % d.get("msg"))
            meta = d["data"]

            dl = c.download_url(appid)
            if dl.get("code") != 0:
                raise RuntimeError("download url: %s" % dl.get("msg"))
            info = dl["data"]

            url = info["url"]
            # CDN 路径里的文件名是 percent-encoded 的（中文名），且已带 "<appid>__" 前缀
            name = urllib.parse.unquote(os.path.basename(urllib.parse.urlsplit(url).path))
            name = name or (appid + ".bin")
            if name.startswith(appid + "__"):
                name = name[len(appid) + 2:]
            dst = os.path.join(out_root, "%s__%s" % (appid, name))

            t0 = time.time()
            size, digest = fetch_to(url, dst, c.device_id)
            dt = max(time.time() - t0, 1e-6)

            size_ok = size == info["size"]
            hash_ok = digest == info["sha256"]
            flag = "OK" if (size_ok and hash_ok) else "MISMATCH"
            print("%s %8d B  %5.1f MB/s  %s" % (prefix, size, size / 1048576 / dt, flag))
            if not (size_ok and hash_ok):
                raise RuntimeError("校验失败 size=%s/%s sha=%s/%s"
                                   % (size, info["size"], digest[:12], info["sha256"][:12]))

            manifest["ok"].append({
                "appid": appid,
                "appName": meta.get("appName"),
                "version": meta.get("version"),
                "category": meta.get("category"),
                "file": os.path.basename(dst),
                "size": size,
                "sha256": digest,
                "verified": True,
            })

            c.report({"event": "bulk_download", "appid": appid,
                      "size": size, "sha256": digest})
        except Exception as exc:  # noqa: BLE001
            print("%s FAILED  %s" % (prefix, exc))
            manifest["failed"].append({"appid": appid, "error": str(exc)})

    mpath = os.path.join(out_root, "manifest.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print()
    print("成功 %d / 共 %d，失败 %d" % (len(manifest["ok"]), len(apps), len(manifest["failed"])))
    print("清单: %s" % mpath)
    return 0 if not manifest["failed"] else 2


if __name__ == "__main__":
    sys.exit(main())
