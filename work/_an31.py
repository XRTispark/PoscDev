# -*- coding: utf-8 -*-
"""打印 883 个 atom 里「有信息量」的部分（过滤掉 1~3 字符的压缩标识符）。"""
import json, os, re

P = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591\atoms_v2.json"
atoms = json.load(open(P, encoding="utf-8"))
print("total", len(atoms))

interesting = []
for i, a in enumerate(atoms):
    if not a:
        continue
    if len(a) <= 3 and re.fullmatch(r"[A-Za-z_$][A-Za-z0-9_$]{0,2}", a):
        continue
    interesting.append((i, a))

print("interesting", len(interesting))
for i, a in interesting:
    print("%4d|%s" % (i, a.replace("\n", "\\n").replace("\r", "")[:220]))
