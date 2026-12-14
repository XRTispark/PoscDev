# -*- coding: utf-8 -*-
"""从 v1 字节码中按 LEB 前缀做容错扫描，收集全部可读字符串并按类别归类。"""
import re, os, json, collections

OUT = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591"
d = open(os.path.join(OUT, "app.js.bin"), "rb").read()


def leb_at(d, i):
    v = 0
    s = 0
    j = i
    while True:
        if j >= len(d):
            return None, i
        b = d[j]
        j += 1
        v |= (b >> 1) << s
        if not (b & 0x80):
            break
        s += 7
        if s > 28:
            return None, i
    return v, j


def printable(s):
    if not s:
        return False
    ok = sum(1 for ch in s if ch.isprintable() or ch in "\n\r\t")
    return ok / len(s) > 0.95


found = {}
i = 0
n = len(d)
while i < n:
    ln, p = leb_at(d, i)
    if ln and 1 <= ln <= 400:
        body = d[p:p + ln]
        if len(body) == ln and all(0x20 <= c < 0x7f or c in (9, 10, 13) for c in body):
            s = body.decode("ascii")
            if len(s) >= 2 and printable(s):
                found.setdefault(p, s)
            i = p + ln
            continue
        wide = d[p:p + ln * 2]
        if len(wide) == ln * 2:
            try:
                s = wide.decode("utf-16-le")
            except UnicodeDecodeError:
                s = None
            if s and printable(s):
                found.setdefault(p, s)
                i = p + ln * 2
                continue
    i += 1

strs = [v for k, v in sorted(found.items())]
print("scanned strings:", len(strs))
json.dump(strs, open(os.path.join(OUT, "strings_scan.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)


def show(title, pred, limit=60):
    got = [s for s in strs if pred(s)]
    print("\n=== %s (%d) ===" % (title, len(got)))
    for s in got[:limit]:
        print("   ", s.replace("\n", "\\n")[:180])


show("URL / 端点", lambda s: "http" in s or "://" in s)
show("模块与 require", lambda s: s in ("fs", "ok", "bridge", "events", "util", "qjs-dbus")
     or "require" in s.lower())
show("文件路径", lambda s: s.startswith("/") and len(s) < 120)
show("jarvis/falcon API", lambda s: "falcon" in s or "jsapi" in s or "jarvis" in s)
show("日志标签", lambda s: s.startswith("[RP]") or "RP]" in s)
show("配置键", lambda s: re.match(r"^(cfg_|save_|favorite)", s) is not None or "cfg_" in s)
