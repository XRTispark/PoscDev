#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""store.posc.net 的本地离线 mock 服务端。

用途：在没有设备、没有外网的机器上，完整复现 pstore 客户端的
      拉取软件库 -> 查详情 -> 下单/授权 -> 取下载地址 -> 下载 -> 上报 流程。

协议来源：releases/cvi/pstore-glibc-S.amr 的字节码取证
          （见 docs/reports/pstore_1.1.40_analysis.html）。

用法：
    python tools/mock_store/mock_server.py --port 8899
    python tools/mock_store/mock_server.py --port 8899 --strict-sign

签名：默认不校验 X-Signature（只记录日志），因为待签串的确切拼接方式尚未
      从字节码中完全还原；身份一律取 X-Device-Id。加 --strict-sign 可打开
      「必填但不验值」的严格模式，用来确认客户端确实发了 5 个签名头。
"""

import argparse
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data")
FILES = os.path.join(ROOT, "files")
STATE_PATH = os.path.join(ROOT, "state.json")

SIGN_HEADERS = (
    "X-Device-Id",
    "X-Timestamp",
    "X-Nonce",
    "X-Signature",
    "X-Device-Storage",
)

_state_lock = threading.Lock()


# --------------------------------------------------------------------------- #
# 状态
# --------------------------------------------------------------------------- #
def load_catalog():
    with open(os.path.join(DATA, "catalog.json"), "r", encoding="utf-8") as f:
        return json.load(f)


def load_state():
    if not os.path.exists(STATE_PATH):
        return {"devices": {}, "orders": {}, "seq": 0}
    with open(STATE_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def save_state(state):
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
    os.replace(tmp, STATE_PATH)


def next_id(state, prefix):
    state["seq"] = int(state.get("seq", 0)) + 1
    return "%s%08d" % (prefix, state["seq"])


def device_record(state, device_id):
    devices = state.setdefault("devices", {})
    rec = devices.get(device_id)
    if rec is None:
        rec = {
            "device_id": device_id,
            "key": secrets.token_hex(32),
            "activated_at": int(time.time()),
            "license": "free",
            "authorized": [],
            "trial": {},
            "agreements": [],
            "installed": {},
            "sponsor": None,
            "report_count": 0,
        }
        devices[device_id] = rec
    return rec


# --------------------------------------------------------------------------- #
# 工具
# --------------------------------------------------------------------------- #
def ok(data=None, **extra):
    body = {"code": 0, "msg": "ok"}
    if data is not None:
        body["data"] = data
    body.update(extra)
    return body


def err(code, msg, http_status=200):
    return ({"code": code, "msg": msg}, http_status)


_HASH_CACHE = {}


def _sha256_cached(path):
    """按 (路径, mtime, size) 缓存 sha256，避免每次列表请求都重算几十 MB。"""
    st = os.stat(path)
    key = (path, st.st_mtime_ns, st.st_size)
    hit = _HASH_CACHE.get(key)
    if hit:
        return hit
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    digest = h.hexdigest()
    _HASH_CACHE[key] = digest
    return digest


def file_meta(catalog, appid):
    for app in catalog["apps"]:
        if app["appid"] == appid:
            path = os.path.join(FILES, app["file"])
            if os.path.exists(path):
                app = dict(app)
                app["size"] = os.path.getsize(path)
                app["sha256"] = _sha256_cached(path)
            return app
    return None


def public_app(app):
    """下发给客户端的应用对象（去掉本地文件字段）。"""
    out = dict(app)
    out.pop("file", None)
    return out


# --------------------------------------------------------------------------- #
# 请求处理
# --------------------------------------------------------------------------- #
class Handler(BaseHTTPRequestHandler):
    server_version = "posc-mock/1.0"
    protocol_version = "HTTP/1.1"

    # ---------------- 基础 ----------------
    def log_message(self, fmt, *args):
        sys.stderr.write("[mock] %s %s\n" % (self.address_string(), fmt % args))

    def _send(self, obj, status=200, ctype="application/json; charset=utf-8"):
        if isinstance(obj, (dict, list)):
            raw = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        else:
            raw = obj
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        try:
            self.wfile.write(raw)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _send_file(self, path):
        if not os.path.exists(path):
            self._send({"code": 404, "msg": "file not found"}, 404)
            return
        size = os.path.getsize(path)
        rng = self.headers.get("Range")
        start, end = 0, size - 1
        status = 200
        if rng:
            m = re.match(r"bytes=(\d*)-(\d*)", rng)
            if m:
                if m.group(1):
                    start = int(m.group(1))
                if m.group(2):
                    end = min(int(m.group(2)), size - 1)
                status = 206
        length = end - start + 1
        self.send_response(status)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(length))
        self.send_header("Accept-Ranges", "bytes")
        if status == 206:
            self.send_header("Content-Range", "bytes %d-%d/%d" % (start, end, size))
        self.end_headers()
        with open(path, "rb") as f:
            f.seek(start)
            remain = length
            while remain > 0:
                chunk = f.read(min(1 << 20, remain))
                if not chunk:
                    break
                try:
                    self.wfile.write(chunk)
                except (BrokenPipeError, ConnectionResetError):
                    return
                remain -= len(chunk)

    # ---------------- 路由 ----------------
    def do_GET(self):
        self._dispatch("GET")

    def do_POST(self):
        self._dispatch("POST")

    def _dispatch(self, method):
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        # 静态文件（下载）
        if path.startswith("/files/"):
            # 客户端对文件名做了 percent-encoding（中文名），必须解码后再落盘查找
            raw_name = urllib.parse.unquote(path[len("/files/"):])
            name = os.path.basename(raw_name.replace("\\", "/"))
            self._send_file(os.path.join(FILES, name))
            return

        body = {}
        if method == "POST":
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n) if n else b""
            if raw:
                try:
                    body = json.loads(raw.decode("utf-8"))
                except Exception:
                    body = {"_raw": raw.decode("utf-8", "replace")}

        ctx = {
            "method": method,
            "path": path,
            "query": query,
            "body": body,
            "headers": self.headers,
            "device_id": self.headers.get("X-Device-Id") or "dev-local-0001",
            "strict": getattr(self.server, "strict_sign", False),
            "catalog": self.server.catalog,
        }

        if ctx["strict"]:
            missing = [h for h in SIGN_HEADERS if not self.headers.get(h)]
            if missing:
                self._send({"code": 401, "msg": "missing headers: " + ",".join(missing)})
                return

        route = ROUTES.get((method, path))
        if route is None:
            # 允许 /api/device/software/detail?id= 这类 GET
            self._send({"code": 404, "msg": "no route: %s %s" % (method, path)}, 404)
            return

        try:
            result = route(ctx)
        except Exception as exc:  # 便于调试
            import traceback

            traceback.print_exc()
            self._send({"code": 500, "msg": "handler error: %s" % exc}, 500)
            return

        if result is None:
            return
        payload, status = result if isinstance(result, tuple) else (result, 200)
        self._send(payload, status)


# --------------------------------------------------------------------------- #
# 路由实现
# --------------------------------------------------------------------------- #
def r_activate(ctx):
    state = load_state()
    with _state_lock:
        rec = device_record(state, ctx["device_id"])
        rec["sku"] = ctx["body"].get("sku") or ctx["body"].get("sn") or "UNKNOWN"
        rec["key"] = secrets.token_hex(32)
        save_state(state)
    return ok(
        {
            "device_id": rec["device_id"],
            "device_key": rec["key"],
            "sku": rec["sku"],
            "server_time": int(time.time()),
        }
    )


def r_rotate_key(ctx):
    state = load_state()
    with _state_lock:
        rec = device_record(state, ctx["device_id"])
        rec["key"] = secrets.token_hex(32)
        save_state(state)
    return ok({"device_key": rec["key"], "server_time": int(time.time())})


def r_license(ctx):
    state = load_state()
    rec = device_record(state, ctx["device_id"])
    return ok(
        {
            "device_id": rec["device_id"],
            "license": rec.get("license", "free"),
            "authorized": rec.get("authorized", []),
            "trial": rec.get("trial", {}),
            "server_time": int(time.time()),
        }
    )


def r_list(ctx):
    catalog = ctx["catalog"]
    q = ctx["query"]
    keyword = (q.get("keyword") or [""])[0].strip().lower()
    category = (q.get("category") or [""])[0].strip()
    page = int((q.get("page") or ["1"])[0] or 1)
    page_size = int((q.get("page_size") or ["10"])[0] or 10)

    items = catalog["apps"]
    if keyword:
        items = [
            a
            for a in items
            if keyword in a["appid"].lower()
            or keyword in a["appName"].lower()
            or keyword in a.get("developer", "").lower()
        ]
    if category:
        items = [a for a in items if a.get("category") == category]

    total = len(items)
    start = max(0, (page - 1) * page_size)
    page_items = [public_app(file_meta(catalog, a["appid"]) or a) for a in items[start : start + page_size]]
    return ok(
        {
            "items": page_items,
            "total": total,
            "page": page,
            "page_size": page_size,
            "categories": sorted({a.get("category") for a in catalog["apps"] if a.get("category")}),
            "cdn_origins": catalog["cdn_origins"],
        }
    )


def r_search(ctx):
    ctx2 = dict(ctx)
    q = dict(ctx["query"])
    q["keyword"] = ctx["query"].get("q") or ctx["query"].get("keyword") or [""]
    ctx2["query"] = q
    return r_list(ctx2)


def r_detail(ctx):
    catalog = ctx["catalog"]
    appid = (
        (ctx["query"].get("appid") or [""])[0]
        or ctx["body"].get("appid")
        or (ctx["query"].get("id") or [""])[0]
    )
    app = file_meta(catalog, appid)
    if not app:
        return err(404, "app not found: %s" % appid)
    state = load_state()
    rec = device_record(state, ctx["device_id"])
    out = public_app(app)
    out["authorized"] = appid in rec.get("authorized", [])
    out["trial_active"] = bool(rec.get("trial", {}).get(appid))
    out["announcements"] = catalog.get("announcements", [])
    return ok(out)


def r_download(ctx):
    catalog = ctx["catalog"]
    appid = (ctx["query"].get("appid") or [""])[0] or ctx["body"].get("appid")
    app = file_meta(catalog, appid)
    if not app:
        return err(404, "app not found: %s" % appid)

    token = secrets.token_hex(8)
    base = catalog["cdn_origins"][0]
    url = base.rstrip("/") + "/" + urllib.parse.quote(app["file"]) + "?token=" + token
    return ok(
        {
            "appid": appid,
            "url": url,
            "size": app["size"],
            "sha256": app["sha256"],
            "expires_in": 600,
            "cdn_origins": catalog["cdn_origins"],
        }
    )


def r_order_create(ctx):
    catalog = ctx["catalog"]
    body = ctx["body"]
    appid = body.get("appid")
    app = file_meta(catalog, appid)
    if not app:
        return err(404, "app not found: %s" % appid)
    state = load_state()
    with _state_lock:
        order_id = next_id(state, "ORD")
        order = {
            "order_id": order_id,
            "appid": appid,
            "device_id": ctx["device_id"],
            "channel": body.get("channel") or "alipay",
            "billing_type": body.get("billing_type") or app.get("billing_type") or "free",
            "amount": body.get("amount", app.get("lifetime_price") or 0),
            "status": "pending",
            "created_at": int(time.time()),
            "pay_expires_at": int(time.time()) + 900,
        }
        state.setdefault("orders", {})[order_id] = order
        save_state(state)
    return ok(order)


def r_order_status(ctx):
    state = load_state()
    order_id = (ctx["query"].get("order_id") or [""])[0] or ctx["body"].get("order_id")
    order = state.get("orders", {}).get(order_id)
    if not order:
        return err(404, "order not found: %s" % order_id)
    # mock：查询即视为已支付并授权
    if order["status"] != "paid":
        with _state_lock:
            order["status"] = "paid"
            order["paid_at"] = int(time.time())
            rec = device_record(state, order["device_id"])
            if order["appid"] not in rec.setdefault("authorized", []):
                rec["authorized"].append(order["appid"])
            save_state(state)
    return ok(order)


def r_trial(ctx):
    catalog = ctx["catalog"]
    appid = ctx["body"].get("appid")
    app = file_meta(catalog, appid)
    if not app:
        return err(404, "app not found: %s" % appid)
    if not app.get("can_trial"):
        return err(403, "app does not support trial")
    state = load_state()
    with _state_lock:
        rec = device_record(state, ctx["device_id"])
        days = int(app.get("trial_days") or 0)
        rec.setdefault("trial", {})[appid] = {
            "start": int(time.time()),
            "end": int(time.time()) + days * 86400,
        }
        save_state(state)
    return ok({"appid": appid, "trial_days": days, "trial": rec["trial"][appid]})


def r_report(ctx):
    state = load_state()
    with _state_lock:
        rec = device_record(state, ctx["device_id"])
        rec["report_count"] = int(rec.get("report_count", 0)) + 1
        rec["last_report"] = ctx["body"]
        rec["last_at"] = int(time.time())
        save_state(state)
    return ok({"received": True, "report_count": rec["report_count"]})


def r_announcements(ctx):
    return ok({"items": ctx["catalog"].get("announcements", [])})


def r_agreements(ctx):
    return ok({"items": ctx["catalog"].get("agreements", [])})


def r_agreements_accept(ctx):
    state = load_state()
    ids = ctx["body"].get("ids") or ctx["body"].get("accepted") or []
    with _state_lock:
        rec = device_record(state, ctx["device_id"])
        merged = set(rec.get("agreements", [])) | set(ids)
        rec["agreements"] = sorted(merged)
        rec["consented_version"] = ctx["body"].get("version") or "2026.1"
        save_state(state)
    return ok({"accepted": rec["agreements"], "consented_version": rec["consented_version"]})


def r_check_update(ctx):
    state = load_state()
    rec = device_record(state, ctx["device_id"])
    # mock：固定返回一个比 1.1.40 更高的版本，方便验证更新分支
    return ok(
        {
            "has_update": True,
            "latest_version": "1.1.41",
            "current_version": ctx["body"].get("version") or "1.1.40",
            "url": ctx["catalog"]["cdn_origins"][0].rstrip("/") + "/pstore-glibc-S.amr",
            "changelog": "mock: 1. 修复下载校验\n2. 优化启动速度",
            "force": False,
            "self_update": rec.get("self_update", False),
        }
    )


def r_sponsors(ctx):
    return ok({"items": ctx["catalog"].get("sponsor_tiers", [])})


def r_sponsor_tiers(ctx):
    return ok({"items": ctx["catalog"].get("sponsor_tiers", [])})


def r_sponsor_order(ctx):
    state = load_state()
    tier = ctx["body"].get("tier") or "bronze"
    with _state_lock:
        order_id = next_id(state, "SPO")
        state.setdefault("orders", {})[order_id] = {
            "order_id": order_id,
            "type": "sponsor",
            "tier": tier,
            "device_id": ctx["device_id"],
            "status": "pending",
            "created_at": int(time.time()),
        }
        save_state(state)
    return ok(state["orders"][order_id])


def r_cdn_probe(ctx):
    origins = ctx["catalog"]["cdn_origins"]
    results = []
    for o in origins:
        results.append({"origin": o, "ok": o.startswith("http://127.0.0.1"), "rtt_ms": 1})
    return ok({"results": results, "chosen": origins[0]})


def r_app_lock(ctx):
    return ok({"locked": False, "pin_set": False})


def r_app_lock_ack(ctx):
    return ok({"locked": False})


def r_sponsors_clear(ctx):
    state = load_state()
    with _state_lock:
        rec = device_record(state, ctx["device_id"])
        rec["sponsor"] = None
        save_state(state)
    return ok({"cleared": True})


ROUTES = {
    ("POST", "/api/device/activate"): r_activate,
    ("POST", "/api/device/rotate-key"): r_rotate_key,
    ("POST", "/api/device/license"): r_license,
    ("POST", "/api/device/software"): r_list,
    ("GET", "/api/device/software"): r_list,
    ("GET", "/api/device/software/search"): r_search,
    ("POST", "/api/device/software/search"): r_search,
    ("GET", "/api/device/software/detail"): r_detail,
    ("POST", "/api/device/software/detail"): r_detail,
    ("GET", "/api/device/software/download"): r_download,
    ("POST", "/api/device/software/download"): r_download,
    ("POST", "/api/device/order/create"): r_order_create,
    ("GET", "/api/device/order/status"): r_order_status,
    ("POST", "/api/device/order/status"): r_order_status,
    ("POST", "/api/device/trial"): r_trial,
    ("POST", "/api/device/report"): r_report,
    ("GET", "/api/device/announcements"): r_announcements,
    ("GET", "/api/device/agreements"): r_agreements,
    ("POST", "/api/device/agreements/accept"): r_agreements_accept,
    ("GET", "/api/device/update"): r_check_update,
    ("POST", "/api/device/update"): r_check_update,
    ("GET", "/api/device/sponsors"): r_sponsors,
    ("POST", "/api/device/sponsors"): r_sponsors,
    ("POST", "/api/device/sponsors/clear"): r_sponsors_clear,
    ("GET", "/api/device/sponsor/tiers"): r_sponsor_tiers,
    ("POST", "/api/device/sponsor/order"): r_sponsor_order,
    ("GET", "/api/pstore/cdn-probe"): r_cdn_probe,
    ("GET", "/api/device/app-lock"): r_app_lock,
    ("POST", "/api/device/app-lock"): r_app_lock,
    ("POST", "/api/device/app-lock/ack"): r_app_lock_ack,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8899)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--strict-sign", action="store_true", help="要求 5 个签名头齐全（不校验值）")
    args = ap.parse_args()

    os.makedirs(FILES, exist_ok=True)
    catalog = load_catalog()
    ThreadingHTTPServer.allow_reuse_address = True
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    srv.strict_sign = args.strict_sign
    srv.catalog = catalog
    print("mock store on http://%s:%d  (strict_sign=%s)" % (args.host, args.port, args.strict_sign))
    print("static files: %s" % FILES)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nbye")


if __name__ == "__main__":
    main()
