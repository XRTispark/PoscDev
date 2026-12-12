#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""模拟 pstore 客户端：对着本地 mock 服务端跑完整流程。

流程（对应 store-*.js.bin 里的调用顺序）：
  1. activate            设备激活，拿 device_key
  2. license             查授权
  3. software (list)     拉软件库第一页
  4. software/search     关键字搜索
  5. software/detail     查详情
  6. trial / order       试用或下单（付费应用）
  7. software/download   取下载地址
  8. GET url             真下载到本地，校验 size + sha256
  9. report              上报

用法：
    python tools/mock_store/client_sim.py                 # 默认 http://127.0.0.1:8899
    python tools/mock_store/client_sim.py --base http://127.0.0.1:8899 --out work/mock_dl
"""

import argparse
import hashlib
import hmac
import json
import os
import random
import string
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))

# 与字节码一致的 5 个签名头
SIGN_HEADERS = ["X-Device-Id", "X-Timestamp", "X-Nonce", "X-Signature", "X-Device-Storage"]


def nonce(n=16):
    return "".join(random.choice(string.ascii_letters + string.digits) for _ in range(n))


class StoreClient:
    def __init__(self, base, device_id=None, device_storage="mock", verbose=True):
        self.base = base.rstrip("/")
        self.device_id = device_id or ("dev-" + nonce(12).lower())
        self.device_storage = device_storage
        self.device_key = None
        self.verbose = verbose
        self.log = []

    # ---------------- 传输层 ----------------
    def _headers(self, method, path, query, body_bytes):
        ts = str(int(time.time()))
        n = nonce()
        # 待签串的精确拼法尚未从字节码还原，这里用最保守的一种，
        # mock 默认不验签，--strict-sign 只检查头是否齐全。
        canon = "\n".join(
            [method.upper(), path, query or "", ts, n, hashlib.sha256(body_bytes).hexdigest()]
        )
        secret = (self.device_key or "unactivated").encode()
        sig = hmac.new(secret, canon.encode(), hashlib.sha256).hexdigest()
        return {
            "X-Device-Id": self.device_id,
            "X-Timestamp": ts,
            "X-Nonce": n,
            "X-Signature": sig,
            "X-Device-Storage": self.device_storage,
            "Content-Type": "application/json; charset=utf-8",
        }

    def _call(self, method, path, params=None, body=None, raw=False):
        query = urllib.parse.urlencode(params or {})
        url = self.base + path + (("?" + query) if query else "")
        body_bytes = b"" if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers = self._headers(method, path, query, body_bytes)
        req = urllib.request.Request(url, data=body_bytes if body is not None else None,
                                     headers=headers, method=method)
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw_data = resp.read()
        except urllib.error.HTTPError as e:
            raw_data = e.read()
        dt = (time.time() - t0) * 1000
        if raw:
            return raw_data
        data = json.loads(raw_data.decode("utf-8"))
        if self.verbose:
            print("  %-6s %-38s %6.1fms code=%s" % (method, path, dt, data.get("code")))
        self.log.append({"method": method, "path": path, "params": params,
                         "body": body, "resp": data, "ms": round(dt, 1)})
        return data

    # ---------------- 业务层 ----------------
    def activate(self, sku="MOCK-SN-0001"):
        r = self._call("POST", "/api/device/activate", body={"sku": sku, "sn": sku})
        if r.get("code") == 0:
            self.device_key = r["data"]["device_key"]
        return r

    def license(self):
        return self._call("POST", "/api/device/license", body={})

    def list_apps(self, page=1, page_size=10, keyword="", category=""):
        p = {"page": page, "page_size": page_size}
        if keyword:
            p["keyword"] = keyword
        if category:
            p["category"] = category
        return self._call("GET", "/api/device/software", params=p)

    def search(self, q):
        return self._call("GET", "/api/device/software/search", params={"q": q})

    def detail(self, appid):
        return self._call("GET", "/api/device/software/detail", params={"appid": appid})

    def trial(self, appid):
        return self._call("POST", "/api/device/trial", body={"appid": appid})

    def order_create(self, appid, channel="alipay"):
        return self._call("POST", "/api/device/order/create",
                          body={"appid": appid, "channel": channel})

    def order_status(self, order_id):
        return self._call("GET", "/api/device/order/status", params={"order_id": order_id})

    def download_url(self, appid):
        return self._call("GET", "/api/device/software/download", params={"appid": appid})

    def report(self, payload=None):
        return self._call("POST", "/api/device/report", body=payload or {"event": "selftest"})

    # ---------------- 下载 ----------------
    def fetch(self, url, out_dir):
        os.makedirs(out_dir, exist_ok=True)
        name = os.path.basename(urllib.parse.urlsplit(url).path) or "download.bin"
        dst = os.path.join(out_dir, name)
        req = urllib.request.Request(url, headers={"X-Device-Id": self.device_id})
        h = hashlib.sha256()
        total = 0
        t0 = time.time()
        with urllib.request.urlopen(req, timeout=60) as resp, open(dst, "wb") as f:
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                f.write(chunk)
                h.update(chunk)
                total += len(chunk)
        dt = time.time() - t0
        return {"path": dst, "size": total, "sha256": h.hexdigest(),
                "seconds": round(dt, 2),
                "speed_mbps": round(total / 1048576 / dt, 2) if dt > 0 else 0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8899")
    ap.add_argument("--out", default=os.path.join(ROOT, "..", "..", "work", "mock_dl"))
    ap.add_argument("--appid", default="com.posc.demo.free")
    args = ap.parse_args()
    out_dir = os.path.abspath(args.out)

    print("== 1. activate")
    c = StoreClient(args.base)
    print("   device_id =", c.device_id)
    r = c.activate()
    if r.get("code") != 0:
        print("activate failed:", r)
        return 1
    print("   device_key =", c.device_key[:16] + "...")

    print("== 2. license")
    c.license()

    print("== 3. list")
    r = c.list_apps(page=1, page_size=10)
    items = r["data"]["items"]
    total = r["data"]["total"]
    print("   total=%d  page_items=%d  categories=%s" % (total, len(items), r["data"]["categories"]))
    for it in items:
        print("     - %-24s %-8s v%-8s paid=%-5s trial=%-2s size=%d"
              % (it["appid"], it.get("appName"), it.get("version"),
                 it.get("is_paid"), it.get("trial_days"), it.get("size", 0)))

    print("== 4. search '示例'")
    r = c.search("示例")
    print("   hits=%d" % r["data"]["total"])

    print("== 5. detail %s" % args.appid)
    r = c.detail(args.appid)
    d = r["data"]
    print("   %s v%s paid=%s can_trial=%s authorized=%s sha256=%s"
          % (d["appid"], d["version"], d["is_paid"], d["can_trial"],
             d["authorized"], (d.get("sha256") or "")[:16] + "..."))

    print("== 6. authorization branch")
    if d.get("is_paid") and not d.get("authorized"):
        if d.get("can_trial"):
            r = c.trial(args.appid)
            print("   trial:", r.get("msg"), r.get("data", {}).get("trial_days"))
        o = c.order_create(args.appid)
        oid = o["data"]["order_id"]
        print("   order:", oid, o["data"]["status"], o["data"]["amount"])
        s = c.order_status(oid)
        print("   order status ->", s["data"]["status"])
    else:
        print("   free app, skip order")

    print("== 7. download url")
    r = c.download_url(args.appid)
    dl = r["data"]
    print("   url=%s" % dl["url"])
    print("   expect size=%d sha256=%s" % (dl["size"], dl["sha256"][:16] + "..."))

    print("== 8. real fetch")
    got = c.fetch(dl["url"], out_dir)
    print("   saved=%s" % got["path"])
    print("   size=%d (%s)  %.1f MB/s" % (got["size"], "OK" if got["size"] == dl["size"] else "MISMATCH",
                                         got["speed_mbps"]))
    ok_hash = got["sha256"] == dl["sha256"]
    print("   sha256=%s %s" % (got["sha256"][:16] + "...", "OK" if ok_hash else "MISMATCH"))

    print("== 9. report")
    r = c.report({"event": "download_ok", "appid": args.appid,
                  "size": got["size"], "sha256": got["sha256"]})
    print("   report_count =", r["data"]["report_count"])

    print()
    print("RESULT:", "PASS" if (got["size"] == dl["size"] and ok_hash) else "FAIL")
    return 0 if (got["size"] == dl["size"] and ok_hash) else 2


if __name__ == "__main__":
    sys.exit(main())
