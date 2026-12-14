# -*- coding: utf-8 -*-
"""看 atom 表之后（0xf0a 起）的结构：模块列表 / 函数头。"""
import os

P = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591\app.js.bin"
Q = r"E:\A CODING\LoliCVi\work\pkg_144_clean\app.js.bin"
a = open(P, "rb").read()
b = open(Q, "rb").read()

for name, d in (("patched(ok)", a), ("original(fs)", b)):
    print("=== %s ===" % name)
    print("  bytes 0xf00-0xf40:", d[0xf00:0xf40].hex())
    print("  ascii:", d[0xf00:0xf40])
    print("  tail 64:", d[-64:].hex())
    print()

print("both files differ only at atom[1]:", a[:0xf0a] != b[:0xf0a])
seg_a, seg_b = a[0xf0a:], b[0xf0a:]
print("segments after table identical:", seg_a == seg_b, "len", len(seg_a))
print("head of segment:", seg_a[:80].hex())
