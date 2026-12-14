# -*- coding: utf-8 -*-
"""1) 对 pstore 包跑两种解析器，对照 atom 数与可读性。
   2) 统计全仓 .js.bin 在标准 LEB 下的总模块数 / 总 atom 数。
"""
import os, glob, io, zipfile, sys

ROOT = r"E:\A CODING\LoliCVi"
sys.path.insert(0, os.path.join(ROOT, "tools", "analyze"))
import qjs_atoms_v2 as v2


def leb_std(d, i):
    v = 0; s = 0
    while True:
        b = d[i]; i += 1
        v |= (b & 0x7f) << s
        if not (b & 0x80):
            return v, i
        s += 7


def parse_std(d):
    cnt, pos = leb_std(d, 1)
    atoms = []
    for _ in range(cnt):
        v, pos = leb_std(d, pos)
        wide, n = v & 1, v >> 1
        if n == 0:
            atoms.append(""); continue
        need = n * 2 if wide else n
        raw = d[pos:pos + need]
        atoms.append(raw.decode("utf-16-le" if wide else "latin-1"))
        pos += need
    return atoms, pos, cnt


def nonprint(atoms):
    c = 0
    for a in atoms:
        for ch in a:
            if ord(ch) < 32 and ch not in "\t\n\r":
                c += 1
    return c


pstore = os.path.join(ROOT, "releases", "cvi", "pstore-glibc-S.amr")
z = zipfile.ZipFile(pstore)
mods = [n for n in z.namelist() if n.endswith(".js.bin")]
print("pstore 模块数:", len(mods))
ta = tb = 0
diff = []
for n in mods:
    d = z.read(n)
    a_std, end_std, cnt_std = parse_std(d)
    atoms_v2, end_v2, st_v2, cnt_v2 = v2.parse(d)
    ta += len(a_std); tb += len(atoms_v2)
    same = a_std == atoms_v2
    if not same:
        diff.append((n, len(a_std), len(atoms_v2), nonprint(a_std), nonprint(atoms_v2), st_v2))
    print("%-34s std=%-5d v2=%-5d %s  end std=0x%-5x v2=0x%-5x ctrl std=%d v2=%d %s" % (
        n[:34], len(a_std), len(atoms_v2), "SAME" if same else "DIFF",
        end_std, end_v2, nonprint(a_std), nonprint(atoms_v2), st_v2))
print("\n合计 atom: std=%d  v2=%d" % (ta, tb))
print("不一致模块数:", len(diff))
for x in diff[:10]:
    print("  ", x)
