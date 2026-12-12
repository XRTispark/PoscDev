# -*- coding: utf-8 -*-
"""记录每项原本的 wide 标志（而不是重编码时再猜），要求 100% 逐字节还原。"""
import os, zipfile, sys

ROOT = r"E:\A CODING\LoliCVi"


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
    """返回 [(text, wide, raw_bytes), ...], end, count"""
    cnt, pos = leb_std(d, 1)
    items = []
    for _ in range(cnt):
        v, pos = leb_std(d, pos)
        wide, n = v & 1, v >> 1
        if n == 0:
            items.append(("", 0, b"")); continue
        need = n * 2 if wide else n
        raw = d[pos:pos + need]
        items.append((raw.decode("utf-16-le" if wide else "latin-1"), wide, raw))
        pos += need
    return items, pos, cnt


def encode(items):
    out = bytearray(b"\x01")
    out += leb_enc(len(items))
    for text, wide, raw in items:
        if not raw:
            out += b"\x00"
            continue
        out += leb_enc((len(raw) // 2 if wide else len(raw)) << 1 | wide)
        out += raw
    return bytes(out)


cases = []
for p, lbl in [
    (os.path.join(ROOT, "work", "harmony_8001793430496591", "app.js.bin"), "randompic 1.4.4 (ok)"),
    (os.path.join(ROOT, "work", "pkg_144_clean", "app.js.bin"), "randompic 1.4.4 (fs)"),
    (os.path.join(ROOT, "work", "device_randomimage2", "app.js.bin"), "randompic 1.7.9"),
]:
    if os.path.exists(p):
        cases.append((lbl, open(p, "rb").read()))

zp = zipfile.ZipFile(os.path.join(ROOT, "releases", "cvi", "pstore-glibc-S.amr"))
for n in zp.namelist():
    if n.endswith(".js.bin"):
        cases.append(("pstore/" + n, zp.read(n)))

bad = 0
tot_atoms = 0
for label, d in cases:
    items, end, cnt = parse_std(d)
    re_enc = encode(items)
    tot_atoms += len(items)
    if re_enc == d[:len(re_enc)] and len(re_enc) == end:
        continue
    bad += 1
    print("MISMATCH %-40s enc=%d end=%d" % (label, len(re_enc), end))
    nb = min(len(re_enc), end)
    print("   diffs:", [i for i in range(nb) if re_enc[i] != d[i]][:8])

print("模块数 %d，总 atom %d，逐字节还原失败 %d 个" % (len(cases), tot_atoms, bad))
