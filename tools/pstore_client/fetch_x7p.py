#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""按 X7P 机型拉取 PStore 商店应用，产物落到 pstoredownloadrk/。

与 A7 的流程完全一致（模拟笔端 fetch），只是设备凭据换成 X7P 的：
  tools/pstore_client/device_x7p.json  (sku=OVERHEAD_Y02_SKU_CHN_PLUS)

用法：
    python tools/pstore_client/fetch_x7p.py
    python tools/pstore_client/fetch_x7p.py --out pstoredownloadrk --list-only
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import pstore_client as P  # noqa: E402

DEVICE_FILE = os.path.join(HERE, "device_x7p.json")


def main() -> int:
    ap = argparse.ArgumentParser(description="X7P PStore 应用拉取")
    ap.add_argument("--out", default="pstoredownloadrk", help="输出目录")
    ap.add_argument("--list-only", action="store_true", help="只列目录，不下载")
    ap.add_argument("--json", action="store_true", help="列表输出 JSON")
    args = ap.parse_args()

    with open(DEVICE_FILE, encoding="utf-8") as f:
        device = json.load(f)

    P.ensure_consent(device)
    cat = P.fetch_catalog(device, device["sku"])
    apps = cat["software"]
    total = sum(int(a.get("size") or 0) for a in apps)
    print("[catalog] 机型 %s（%s）可见 %d 个应用，共 %s" % (
        cat["device"]["name"], cat["device"]["sku"], len(apps),
        P.fmt_size(total)))

    if args.list_only:
        if args.json:
            print(json.dumps(apps, ensure_ascii=False, indent=2))
        else:
            for a in apps:
                print("%-20s %-20s %-10s %-9s %s %s" % (
                    a["appid"], a["app_name"][:20], a["latest_version"],
                    a.get("category", ""), P.fmt_size(int(a.get("size") or 0)),
                    "" if a.get("download_url") else "(unauthorized)"))
        return 0

    os.makedirs(args.out, exist_ok=True)
    ok, failed = [], []
    for i, a in enumerate(apps, 1):
        e = P.download_app(device, a, args.out)
        if e["ok"]:
            ok.append(e)
            flag = "cached" if e.get("cached") else (
                "OK" if e["size_match"] is not False and e["checksum_match"] is not False else "MISMATCH")
            print("  [%d/%d] %-20s %-20s %10s  %s" % (
                i, len(apps), e["appid"], e["app_name"][:20],
                P.fmt_size(e["size"]), flag), flush=True)
        else:
            failed.append(e)
            print("  [%d/%d] %-20s FAILED: %s" % (
                i, len(apps), e["appid"], e["error"]), flush=True)

    manifest = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "base": P.BASE,
        "device": {"device_id": device["device_id"], "sku": device["sku"],
                   "model": cat["device"]["name"]},
        "count": len(apps),
        "ok": ok,
        "failed": failed,
    }
    mpath = os.path.join(args.out, "manifest.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    bad = [e for e in ok if e["size_match"] is False or e["checksum_match"] is False]
    print("\n成功 %d / 共 %d，失败 %d，校验不符 %d" % (len(ok), len(apps), len(failed), len(bad)))
    print("清单: %s" % os.path.abspath(mpath))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
