"""PStore 设备端客户端（模拟笔端 fetch）。

复刻笔上 PStore 的真实调用链：
  1. POST /api/device/activate          注册设备，换 secret_key
  2. GET  /api/device/agreements        查协议状态
  3. POST /api/device/agreements/accept 同意协议（否则一律 403 consent_required）
  4. GET  /api/device/software?sku=...  取该机型可见的授权应用列表
  5. GET  /api/device/download/<token>  下真实安装包

请求签名（逆向自 store-*.js.bin 的 signRequestHeaders）：
    msg = METHOD \\n path \\n query \\n ts \\n nonce \\n sha256hex(body)
    X-Signature = HMAC-SHA256(secret_key, msg) 的 hex
    ts 用**秒级**时间戳；毫秒会被判 DEVICE_AUTH_EXPIRED。

用法：
    python pstore_client.py --activate --sku OVERHEAD_Y09_SKU_CHN_PRO
    python pstore_client.py --list
    python pstore_client.py --download-all --out pstoredownload
"""
from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import sys
import time
import urllib.error
import urllib.request
import uuid

BASE = os.environ.get("PSTORE_BASE", "https://store.posc.net")
STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "device.json")
UA = "PStore/1.2.4"


# ---------------------------------------------------------------- 签名 / 请求
def sign(method: str, path: str, query: str, ts: str, nonce: str, body: bytes, secret: str) -> str:
    msg = "\n".join([method.upper(), path, query, ts, nonce, hashlib.sha256(body).hexdigest()])
    return hmac.new(secret.encode(), msg.encode(), hashlib.sha256).hexdigest()


def request(device: dict, method: str, path: str, query: str = "", body: bytes = b"",
            timeout: int = 180):
    """发一个已签名请求，返回 (status, bytes, headers)。"""
    ts = str(int(time.time()))          # 秒级，必须是秒
    nonce = uuid.uuid4().hex
    headers = {
        "User-Agent": UA,
        "X-Device-Id": device["device_id"],
        "X-Timestamp": ts,
        "X-Nonce": nonce,
        "X-Signature": sign(method, path, query, ts, nonce, body, device["secret_key"]),
        "X-Device-Storage": device.get("storage_fingerprint", ""),
        "Content-Type": "application/json",
    }
    url = BASE + path + (("?" + query) if query else "")
    req = urllib.request.Request(url, data=body or None, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)
    except Exception as e:  # 网络层
        return -1, str(e).encode(), {}


# ---------------------------------------------------------------- 设备注册
def activate(sku: str, device_id: str | None = None, storage: str = "") -> dict:
    """注册一台虚拟设备。storageFingerprint 可留空。"""
    dev = device_id or hashlib.sha256(os.urandom(32)).hexdigest()
    body = json.dumps({"device_id": dev, "sku": sku, "storageFingerprint": storage}).encode()
    req = urllib.request.Request(
        BASE + "/api/device/activate", data=body, method="POST",
        headers={"User-Agent": UA, "Content-Type": "application/json", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            st, raw = resp.status, resp.read()
    except urllib.error.HTTPError as e:
        st, raw = e.code, e.read()
    data = json.loads(raw.decode("utf-8", "ignore"))
    if st not in (200, 201):
        raise SystemExit("activate 失败 %s: %s" % (st, raw[:300]))
    rec = {
        "device_id": data["device_id"],
        "secret_key": data["secret_key"],
        "sku": sku,
        "key_version": data.get("key_version", 1),
        "storage_fingerprint": data.get("storage_fingerprint", ""),
        "activated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    save_state(rec)
    return rec


def save_state(rec: dict) -> None:
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(rec, f, ensure_ascii=False, indent=2)


def load_state() -> dict:
    if not os.path.exists(STATE):
        raise SystemExit("还没有设备凭据，先跑 --activate --sku <SKU>")
    with open(STATE, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- 协议
def ensure_consent(device: dict) -> None:
    """把待同意的协议一次性 accept 掉；已同意则直接返回。"""
    st, raw, _ = request(device, "GET", "/api/device/agreements")
    if st != 200:
        raise SystemExit("取协议状态失败 %s: %s" % (st, raw[:200]))
    d = json.loads(raw.decode("utf-8"))
    pending = d.get("pending") or []
    if not pending:
        return
    items = [{"type": it["type"], "version": it["version"]}
             for it in d["items"] if it["type"] in pending]
    body = json.dumps({"items": items}).encode()
    st, raw, _ = request(device, "POST", "/api/device/agreements/accept", body=body)
    if st != 200:
        raise SystemExit("同意协议失败 %s: %s" % (st, raw[:300]))
    print("[consent] 已同意: %s" % ", ".join(i["type"] for i in items))


# ---------------------------------------------------------------- 列表 / 下载
def fetch_catalog(device: dict, sku: str) -> dict:
    st, raw, _ = request(device, "GET", "/api/device/software", "sku=" + sku)
    if st != 200:
        raise SystemExit("取应用列表失败 %s: %s" % (st, raw[:300]))
    return json.loads(raw.decode("utf-8"))


def _file_name(app: dict) -> str:
    name = app["app_name"]
    token = app["download_url"].rsplit("/", 1)[-1]
    safe = "".join(c for c in name if c not in '\\/:*?"<>|').strip() or token
    return "%s_%s_%s.%s" % (app["appid"], safe, app["latest_version"],
                            app.get("pkg_format") or "amr")


def download_app(device: dict, app: dict, outdir: str, skip_existing: bool = True,
                 timeout: int = 180) -> dict:
    """下载单个应用，返回清单条目。已存在且大小对得上就跳过（断点续跑）。"""
    name = app["app_name"]
    fname = _file_name(app)
    path = os.path.join(outdir, fname)
    expect = int(app.get("size") or 0)

    # 未授权/未购买的应用 download_url 是空串，硬下只会拿到站点 HTML
    if not app.get("download_url"):
        return {"appid": app["appid"], "app_name": name, "ok": False,
                "error": "unauthorized (download_url 为空，需先购买)"}

    if skip_existing and os.path.exists(path):
        sz = os.path.getsize(path)
        if not expect or sz == expect:
            with open(path, "rb") as f:
                sha = hashlib.sha256(f.read()).hexdigest()
            return {"appid": app["appid"], "app_name": name, "version": app["latest_version"],
                    "category": app.get("category", ""), "pkg_format": app.get("pkg_format", ""),
                    "file": fname, "size": sz, "sha256": sha,
                    "checksum_match": (sha == app["checksum"]) if app.get("checksum") else None,
                    "size_match": True, "ok": True, "ms": 0, "cached": True}

    t0 = time.time()
    st, data, hd = 0, b"", {}
    for attempt in range(3):
        st, data, hd = request(device, "GET", app["download_url"], timeout=timeout)
        if st == 200:
            break
        time.sleep(1.5 * (attempt + 1))
    dt = time.time() - t0
    if st != 200:
        return {"appid": app["appid"], "app_name": name, "ok": False,
                "error": "HTTP %s %s" % (st, data[:120].decode("utf-8", "ignore"))}

    with open(path, "wb") as f:
        f.write(data)

    sha = hashlib.sha256(data).hexdigest()
    entry = {
        "appid": app["appid"],
        "app_name": name,
        "version": app["latest_version"],
        "category": app.get("category", ""),
        "pkg_format": app.get("pkg_format", ""),
        "file": fname,
        "size": len(data),
        "sha256": sha,
        "checksum_match": (sha == app["checksum"]) if app.get("checksum") else None,
        "size_match": (len(data) == expect) if expect else None,
        "ok": True,
        "ms": int(dt * 1000),
    }
    return entry


def fmt_size(n: int) -> str:
    if n >= 1 << 20:
        return "%.2f MB" % (n / (1 << 20))
    if n >= 1 << 10:
        return "%.1f KB" % (n / (1 << 10))
    return "%d B" % n


# ---------------------------------------------------------------- CLI
def main() -> int:
    ap = argparse.ArgumentParser(description="PStore 设备端客户端")
    ap.add_argument("--activate", action="store_true", help="注册新设备")
    ap.add_argument("--sku", default="OVERHEAD_Y09_SKU_CHN_PRO", help="设备 SKU")
    ap.add_argument("--list", action="store_true", help="列出可见应用")
    ap.add_argument("--download-all", action="store_true", help="下载全部应用")
    ap.add_argument("--download", metavar="APPID", help="只下某个 appid")
    ap.add_argument("--out", default="pstoredownload", help="输出目录")
    ap.add_argument("--json", action="store_true", help="列表输出 JSON")
    args = ap.parse_args()

    if args.activate or not os.path.exists(STATE):
        device = activate(args.sku)
        print("[activate] device_id=%s sku=%s" % (device["device_id"], args.sku))
    else:
        device = load_state()

    ensure_consent(device)
    cat = fetch_catalog(device, device["sku"])
    apps = cat["software"]
    print("[catalog] 机型 %s（%s）可见 %d 个应用，共 %s" % (
        cat["device"]["name"], cat["device"]["sku"], len(apps),
        fmt_size(sum(int(a.get("size") or 0) for a in apps))))

    if args.list:
        if args.json:
            print(json.dumps(apps, ensure_ascii=False, indent=2))
        else:
            for a in apps:
                print("%-20s %-18s %-10s %-9s %s" % (
                    a["appid"], a["app_name"][:18], a["latest_version"],
                    a.get("category", ""), fmt_size(int(a.get("size") or 0))))
        return 0

    targets = apps
    if args.download:
        targets = [a for a in apps if a["appid"] == args.download]
        if not targets:
            raise SystemExit("列表里没有 appid=%s" % args.download)

    if not (args.download_all or args.download):
        return 0

    os.makedirs(args.out, exist_ok=True)
    ok, failed = [], []
    for i, a in enumerate(targets, 1):
        e = download_app(device, a, args.out)
        if e["ok"]:
            ok.append(e)
            flag = "cached" if e.get("cached") else (
                "OK" if e["size_match"] is not False and e["checksum_match"] is not False else "MISMATCH")
            print("  [%d/%d] %-18s %-20s %10s  %s" % (
                i, len(targets), e["appid"], e["app_name"][:18], fmt_size(e["size"]), flag),
                flush=True)
        else:
            failed.append(e)
            print("  [%d/%d] %-18s FAILED: %s" % (i, len(targets), e["appid"], e["error"]),
                  flush=True)

    manifest = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "base": BASE,
        "device": {"device_id": device["device_id"], "sku": device["sku"],
                   "model": cat["device"]["name"]},
        "count": len(targets),
        "ok": ok,
        "failed": failed,
    }
    mpath = os.path.join(args.out, "manifest.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    bad = [e for e in ok if e["size_match"] is False or e["checksum_match"] is False]
    print("\n成功 %d / 共 %d，失败 %d，校验不符 %d" % (len(ok), len(targets), len(failed), len(bad)))
    print("清单: %s" % os.path.abspath(mpath))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
