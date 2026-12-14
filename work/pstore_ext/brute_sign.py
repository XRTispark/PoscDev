"""穷举 signRequestHeaders 的待签串拼法，对着真实服务端验证。

已知（来自 store/local_io 字节码 atom）：
  头: X-Device-Id / X-Timestamp / X-Nonce / X-Signature / X-Device-Storage
  符号: sha256Raw sha256Hex hmacSha256Hex splitUrl escapedPath toHex randomNonce
本脚本不改服务端，只发请求；命中即打印。
"""
import base64
import hashlib
import hmac
import itertools
import json
import sys
import time
import urllib.error
import urllib.request
import uuid

BASE = "https://store.posc.net"
DEVICE = "848071eb339847ebb8e68fb10d8aab3e"
SECRET = "BAPPcqlA8Sf0wIm-AKPr-IScTdph-1bVIjxLm0fx00E"


def request(path, query, headers, method="GET", body=b""):
    url = BASE + path + (("?" + query) if query else "")
    r = urllib.request.Request(url, data=body if method != "GET" else None, method=method)
    for k, v in headers.items():
        r.add_header(k, v)
    try:
        with urllib.request.urlopen(r, timeout=12) as x:
            return x.status, x.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "ignore")
    except Exception as e:
        return -1, str(e)


def encodings(raw):
    yield "hex", raw.hex()
    yield "b64", base64.b64encode(raw).decode()
    yield "b64url", base64.urlsafe_b64encode(raw).decode().rstrip("=")


def candidates(method, path, query, ts, nonce, body=b"", dev=DEVICE, storage=""):
    """产出 (说明, 待签串) 候选。"""
    body_sha = hashlib.sha256(body).hexdigest()
    body_b64 = base64.b64encode(hashlib.sha256(body).digest()).decode()
    fields = {
        "method": method.upper(),
        "path": path,
        "query": query,
        "ts": ts,
        "nonce": nonce,
        "bsha": body_sha,
        "bb64": body_b64,
        "dev": dev,
        "storage": storage,
        "empty": "",
    }
    orders = [
        ("path", "query", "ts", "nonce"),
        ("path", "query", "ts", "nonce", "bsha"),
        ("method", "path", "query", "ts", "nonce"),
        ("method", "path", "query", "ts", "nonce", "bsha"),
        ("method", "path", "query", "bsha", "ts", "nonce"),
        ("path", "query", "bsha", "ts", "nonce"),
        ("ts", "nonce", "path", "query"),
        ("ts", "nonce", "method", "path", "query"),
        ("dev", "ts", "nonce"),
        ("dev", "ts", "nonce", "bsha"),
        ("dev", "method", "path", "query", "ts", "nonce"),
        ("dev", "method", "path", "query", "ts", "nonce", "bsha"),
        ("dev", "ts", "nonce", "method", "path", "query"),
        ("dev", "ts", "nonce", "method", "path", "query", "bsha"),
    ]
    seps = ["\n", "", "&", "|", ":"]
    for order in orders:
        for sep in seps:
            s = sep.join(fields[k] for k in order)
            yield ("%s sep=%r" % ("+".join(order), sep), s)
            yield ("%s sep=%r trailing" % ("+".join(order), sep), s + sep)
    # path+query 合并形态
    full = path + (("?" + query) if query else "")
    for sep in seps:
        yield ("full+ts+nonce sep=%r" % sep, sep.join([full, ts, nonce]))
        yield ("full+ts+nonce+bsha sep=%r" % sep, sep.join([full, ts, nonce, body_sha]))
        yield ("dev+full+ts+nonce sep=%r" % sep, sep.join([dev, full, ts, nonce]))


def main():
    path = "/api/device/license"
    query = ""
    method = "GET"
    ts = str(int(time.time() * 1000))
    nonce = uuid.uuid4().hex
    body = b""
    secret = SECRET.encode()
    print("dev=%s ts=%s" % (DEVICE, ts))
    tried = 0
    for desc, s in candidates(method, path, query, ts, nonce, body):
        if s == "":
            continue
        for algo, sig in (("hmac", None),):
            raw = hmac.new(secret, s.encode(), hashlib.sha256).digest()
            for enc_name, val in encodings(raw):
                tried += 1
                h = {
                    "X-Device-Id": DEVICE,
                    "X-Timestamp": ts,
                    "X-Nonce": nonce,
                    "X-Signature": val,
                    "X-Device-Storage": "",
                }
                st, b = request(path, query, h, method, body)
                if "AUTH_EXPIRED" not in b and "SIGNATURE_INVALID" not in b:
                    print("HIT!", desc, enc_name, st, b[:300])
                    return 0
                if "SIGNATURE_INVALID" in b:
                    print("sig-check reached:", desc, enc_name, st, b[:200])
                    return 0
                if tried % 200 == 0:
                    print("...%d tried" % tried, flush=True)
    print("no hit after", tried)
    return 1


if __name__ == "__main__":
    sys.exit(main())
