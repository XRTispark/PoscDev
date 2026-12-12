# -*- coding: utf-8 -*-
"""v1 atom 表 —— 标准 LEB128 解析。

格式： [0x01 版本] [atom_count LEB128 标准] 每项：
        header = LEB128 标准值 v
        wide   = v & 1
        n      = v >> 1   （码元数）
        data   = wide ? n*UTF-16LE : n*ASCII

旧工具 tools/analyze/qjs_atoms_v1.py 把续位判成 b&0x80 但数据取 b>>1，
并且用 is_ascii 猜宽窄 —— 两处都错，所以 505 个里只能读 226 个。
实际 count = 883，全部可解，表尾 0x355d。
"""
import os, json

P = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591\app.js.bin"
d = open(P, "rb").read()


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
    assert d[0] == 0x01, "version 0x%02x" % d[0]
    cnt, pos = leb(d, 1)
    atoms = []
    for _ in range(cnt):
        v, pos = leb(d, pos)
        wide = v & 1
        n = v >> 1
        if n == 0:
            atoms.append(""); continue
        need = n * 2 if wide else n
        raw = d[pos:pos + need]
        atoms.append(raw.decode("utf-16-le") if wide else raw.decode("latin-1"))
        pos += need
    return atoms, pos, cnt


atoms, end, cnt = parse(d)
print("declared=%d parsed=%d  table ends 0x%x  code starts 0x%x  code %d B" %
      (cnt, len(atoms), end, end, len(d) - end))

OUT = os.path.dirname(P)
json.dump(atoms, open(os.path.join(OUT, "atoms_v2.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

print("\n=== 含中文的 atom ===")
for i, a in enumerate(atoms):
    if any("\u4e00" <= ch <= "\u9fff" for ch in a):
        print("%4d  %s" % (i, a.replace("\n", "\\n")[:200]))

print("\n=== 所有长度>=20 的 atom ===")
for i, a in enumerate(atoms):
    if len(a) >= 20:
        print("%4d  %s" % (i, a.replace("\n", "\\n")[:300]))
