# -*- coding: utf-8 -*-
"""验证标准 LEB128 解析器对 loli 等其它包同样成立（证明旧工具是错的，不是我特判）。"""
import zipfile, io, os, json

CANDIDATES = [
    ("loli v2.1.20", r"C:\Users\34784\Downloads\loli_v2.1.20_满血版.amr"),
    ("loli v1.17.0", r"C:\Users\34784\Downloads\loli_v1.17.0.amr"),
    ("CVI移植工具", r"C:\Users\34784\Downloads\8001782559140681.1_1_15.amr"),
    ("PenBili", r"C:\Users\34784\Downloads\PenBili-rk3566.amr"),
]


def leb(d, i):
    v = 0; s = 0
    while True:
        b = d[i]; i += 1
        v |= (b & 0x7f) << s
        if not (b & 0x80):
            break
        s += 7
    return v, i


def parse(d):
    if not d or d[0] != 0x01:
        return None, 0, 0, "version=0x%02x" % (d[0] if d else -1)
    try:
        cnt, pos = leb(d, 1)
        atoms = []
        for _ in range(cnt):
            v, pos = leb(d, pos)
            wide, n = v & 1, v >> 1
            if n == 0:
                atoms.append(""); continue
            need = n * 2 if wide else n
            raw = d[pos:pos + need]
            if len(raw) < need:
                return atoms, pos, cnt, "截断"
            atoms.append(raw.decode("utf-16-le") if wide else raw.decode("latin-1"))
            pos += need
        return atoms, pos, cnt, "OK"
    except Exception as e:
        return [], 0, 0, repr(e)


for label, p in CANDIDATES:
    if not os.path.exists(p):
        print("%-16s MISSING" % label); continue
    z = zipfile.ZipFile(io.BytesIO(open(p, "rb").read()))
    js = z.read("app.js.bin")
    atoms, end, cnt, st = parse(js)
    print("%-16s %7d B  atoms=%-4d declared=%-4d tail=0x%-5x code=%-6d %s" % (
        label, len(js), len(atoms), cnt, end, len(js) - end, st))
    print("     head:", [a[:18] for a in atoms[:5]])
    if atoms:
        cjk = [a for a in atoms if any("\u4e00" <= c <= "\u9fff" for c in a)]
        print("     CJK atoms:", len(cjk), "| sample:", (cjk[0][:40] if cjk else "-"))
