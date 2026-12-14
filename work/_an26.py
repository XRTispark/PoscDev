# -*- coding: utf-8 -*-
"""正确解析 v1 atom 表：LEB128 值的最低位 = wide 标志，其余 = 码元数。

  raw = leb128(d, i)          # 数据位 (b>>1)，0x80 = 续位
  wide = raw & 1              # 1 = UTF-16LE
  n    = raw >> 1             # 码元数

验证：atom[0] 0x0c=12 -> wide=0 n=6 'app.js'；atom[109] 0x25=37 -> wide=1 n=18
     '随机 Pixiv 插画（含作品信息）'
"""
import os, io, json, sys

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


def parse(d):
    assert d[0] == 0x01, "version 0x%02x" % d[0]
    cnt, pos = leb(d, 1)
    atoms = []
    for k in range(cnt):
        raw, pos = leb(d, pos)
        wide = raw & 1
        n = raw >> 1
        if n == 0:
            atoms.append("")
            continue
        if wide:
            s = d[pos:pos + n * 2].decode("utf-16-le")
            pos += n * 2
        else:
            s = d[pos:pos + n].decode("latin-1")
            pos += n
        atoms.append(s)
    return atoms, pos, cnt


atoms, end, cnt = parse(d)
print("declared=%d parsed=%d  table ends 0x%x, remaining %d B" % (cnt, len(atoms), end, len(d) - end))
print("head:", atoms[:6])
print("tail:", atoms[-6:])

OUT = os.path.join(os.path.dirname(P), "atoms_v2.json")
json.dump(atoms, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", OUT)

print("\n=== CJK atoms ===")
for i, a in enumerate(atoms):
    if any("\u4e00" <= ch <= "\u9fff" for ch in a):
        print("%4d  %s" % (i, a[:160]))
