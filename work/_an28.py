# -*- coding: utf-8 -*-
"""v1 字节码 atom 表 —— 正确解析。

格式： [0x01] [atom_count LEB] 然后每项：
        header  = (n << 1) | wide      ← wide 是头字节的最低位
        data    = wide ? n*UTF-16LE : n*ASCII
  LEB128 的续位仍是 0x80，数据位是 (b>>1)。

验证：atom[0] hdr=0x0c=12 → n=6  wide=0  'app.js'
     atom[109] hdr=0x25=37 → n=18 wide=1  '随机 Pixiv 插画（含作品信息）'
仓库里 tools/analyze/qjs_atoms_v1.py 用的是 is_ascii 猜宽窄，遇到 CJK 会走偏。
"""
import os, json

P = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591\app.js.bin"
d = open(P, "rb").read()


def leb(d, i):
    """返回 (value, next)；value 的 bit0 = wide 标志，其余位 = 码元数。"""
    v = 0
    s = 0
    while True:
        b = d[i]
        i += 1
        v |= (b >> 1) << s
        if not (b & 0x80):
            break
        s += 7
    return v, i


def parse(d):
    assert d[0] == 0x01, "version 0x%02x" % d[0]
    cnt, pos = leb(d, 1)
    atoms = []
    for _ in range(cnt):
        hdr = d[pos]          # 单字节头：(n<<1)|wide
        pos += 1
        n = hdr >> 1
        wide = hdr & 1
        if n == 0:
            atoms.append("")
            continue
        if wide:
            atoms.append(d[pos:pos + n * 2].decode("utf-16-le"))
            pos += n * 2
        else:
            atoms.append(d[pos:pos + n].decode("latin-1"))
            pos += n
    return atoms, pos, cnt


atoms, end, cnt = parse(d)
print("declared=%d parsed=%d  table ends 0x%x  remaining %d B" % (cnt, len(atoms), end, len(d) - end))
print("head:", atoms[:8])
print("tail:", atoms[-8:])

OUT = os.path.join(os.path.dirname(P), "atoms_v2.json")
json.dump(atoms, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote", OUT)

print("\n=== 含中文的 atom ===")
for i, a in enumerate(atoms):
    if any("\u4e00" <= ch <= "\u9fff" for ch in a):
        print("%4d  %s" % (i, a))
