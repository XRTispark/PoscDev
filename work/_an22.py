# -*- coding: utf-8 -*-
"""打印成功解析的 226 个 atom（应用顶层标识符），并按语义分组。"""
import os, sys

P = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591\app.js.bin"
d = open(P, "rb").read()


def leb(d, i):
    v = 0; s = 0
    while True:
        b = d[i]; i += 1
        v |= (b >> 1) << s
        if not (b & 0x80):
            break
        s += 7
    return v, i


cnt, pos = leb(d, 1)
atoms = []
for k in range(cnt):
    try:
        ln, p = leb(d, pos)
    except IndexError:
        break
    narrow = d[p:p + ln]
    if len(narrow) < ln:
        break
    if all(0x20 <= c < 0x7f or c in (9, 10, 13) for c in narrow):
        atoms.append(narrow.decode("ascii")); pos = p + ln
    else:
        wide = d[p:p + ln * 2]
        try:
            s = wide.decode("utf-16-le")
        except UnicodeDecodeError:
            break
        atoms.append(s); pos = p + ln * 2

print("declared", cnt, "parsed", len(atoms))
for k, a in enumerate(atoms):
    print("%4d  %s" % (k, a.replace("\n", "\\n")))
