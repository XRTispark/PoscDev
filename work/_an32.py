# -*- coding: utf-8 -*-
"""用正确解析器对照 v1.4.4(883) 与 v1.7.9，并验证两个文件的 atom 表都能干净走到代码段。"""
import os, json

FILES = [
    ("v1.4.4 原始(fs)", r"E:\A CODING\LoliCVi\work\pkg_144_clean\app.js.bin"),
    ("v1.4.4 设备盘(ok)", r"E:\A CODING\LoliCVi\work\harmony_8001793430496591\app.js.bin"),
    ("v1.7.9", r"E:\A CODING\LoliCVi\work\device_randomimage2\app.js.bin"),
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
    cnt, pos = leb(d, 1)
    atoms = []
    for _ in range(cnt):
        v, pos = leb(d, pos)
        wide, n = v & 1, v >> 1
        if n == 0:
            atoms.append(""); continue
        need = n * 2 if wide else n
        raw = d[pos:pos + need]
        atoms.append(raw.decode("utf-16-le") if wide else raw.decode("latin-1"))
        pos += need
    return atoms, pos, cnt


for label, p in FILES:
    d = open(p, "rb").read()
    atoms, end, cnt = parse(d)
    print("%-20s %6d B  atoms=%-5d tail=0x%-6x code=%-6d  atom0=%r atom1=%r" % (
        label, len(d), len(atoms), end, len(d) - end, atoms[0], atoms[1]))
    if "1.4.4" in label:
        print("     atoms[100:112]:", atoms[100:112])
    print("     CJK count:", sum(1 for a in atoms if any("\u4e00" <= c <= "\u9fff" for c in a)))
    print("     max atom len:", max(len(a) for a in atoms))
    print()
