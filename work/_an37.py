# -*- coding: utf-8 -*-
"""决定性验证：用标准 LEB128 重新编码 atom 表，要求与原文件头部逐字节一致。
若成立，则格式定义确定无疑；同时对照 v2 的表尾偏移。
"""
import os, zipfile, io, sys

ROOT = r"E:\A CODING\LoliCVi"
sys.path.insert(0, os.path.join(ROOT, "tools", "analyze"))
import qjs_atoms_v2 as v2


def leb_enc(v):
    out = bytearray()
    while True:
        b = v & 0x7f
        v >>= 7
        if v:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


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
        atoms.append(d[pos:pos + need].decode("utf-16-le" if wide else "latin-1"))
        pos += need
    return atoms, pos, cnt


def encode(atoms):
    out = bytearray(b"\x01")
    out += leb_enc(len(atoms))
    for a in atoms:
        if not a:
            out += b"\x00"
            continue
        ascii_ok = all(0x20 <= ord(c) < 0x7f or c in "\t\n\r" for c in a)
        if ascii_ok:
            out += leb_enc(len(a) << 1)
            out += a.encode("ascii")
        else:
            out += leb_enc(len(a) << 1 | 1)
            out += a.encode("utf-16-le")
    return bytes(out)


cases = []
for p in [os.path.join(ROOT, "work", "harmony_8001793430496591", "app.js.bin"),
          os.path.join(ROOT, "work", "device_randomimage2", "app.js.bin"),
          os.path.join(ROOT, "work", "pkg_144_clean", "app.js.bin")]:
    if os.path.exists(p):
        cases.append((os.path.basename(os.path.dirname(p)), p, open(p, "rb").read()))

zp = zipfile.ZipFile(os.path.join(ROOT, "releases", "cvi", "pstore-glibc-S.amr"))
for n in ["app.js.bin", "store-9a215eab.js.bin", "settings.js.bin", "CategoryTabs-8197685b.js.bin"]:
    cases.append(("pstore/" + n, n, zp.read(n)))

ok = 0
for label, name, d in cases:
    atoms, end, cnt = parse_std(d)
    re_enc = encode(atoms)
    match = re_enc == d[:len(re_enc)] and len(re_enc) == end
    v2_atoms, v2_end, v2_st, v2_cnt = v2.parse(d)
    print("%-38s atoms=%-5d end=0x%-6x  roundtrip=%s  v2_end=0x%-6x v2_atoms=%-5d %s" % (
        label[:38], len(atoms), end, "IDENTICAL" if match else "MISMATCH(%d vs %d)" % (len(re_enc), end),
        v2_end, len(v2_atoms), "SAME_END" if v2_end == end else ""))
    if match:
        ok += 1
    else:
        nb = min(len(re_enc), end)
        diff = [i for i in range(nb) if re_enc[i] != d[i]][:6]
        print("      first diffs:", diff)
print("\nroundtrip 逐字节一致: %d/%d" % (ok, len(cases)))
