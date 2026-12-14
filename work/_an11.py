# -*- coding: utf-8 -*-
"""用正确的 atom 表解析（tag=1, u16 LE count, 每项 u8 头 = len<<1|wide）取全部原子。"""
import struct, os, json, re

OUT = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591"
b = open(os.path.join(OUT, "app.js.bin"), "rb").read()

count = struct.unpack_from("<H", b, 1)[0]
i = 3
atoms = []
for _ in range(count):
    hdr = b[i]; i += 1
    n = hdr >> 1
    wide = hdr & 1
    if n == 0:
        atoms.append("")
        continue
    if wide:
        s = b[i:i + n * 2].decode("utf-16-le", "replace"); i += n * 2
    else:
        s = b[i:i + n].decode("latin-1"); i += n
    atoms.append(s)

print("count(head)=", count, "parsed=", len(atoms), "data ends at", i, "of", len(b))

longs = [(idx, a) for idx, a in enumerate(atoms) if len(a) >= 25]
print("atoms >=25 chars:", len(longs))
for idx, a in longs:
    print("\n---- atom[%d] len=%d ----" % (idx, len(a)))
    print(a)

json.dump(atoms, open(os.path.join(OUT, "atoms.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)
print("\nwrote atoms.json")
