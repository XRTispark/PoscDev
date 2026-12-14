# -*- coding: utf-8 -*-
"""全仓取证：对每一个 .js.bin 做「解析 → 用记录的 wide 位重编码 → 逐字节比对」。
0 失败即证明格式定义正确，不存在歧义，无需回溯。
"""
import os, glob, zipfile, io, sys, json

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
        if s > 42:
            raise ValueError("leb too long")


def parse_std(d):
    if not d or d[0] != 0x01:
        raise ValueError("version 0x%02x" % (d[0] if d else -1))
    cnt, pos = leb_std(d, 1)
    items = []
    for _ in range(cnt):
        v, pos = leb_std(d, pos)
        wide, n = v & 1, v >> 1
        if n == 0:
            items.append(("", 0, b"")); continue
        need = n * 2 if wide else n
        if pos + need > len(d):
            raise ValueError("truncated at atom %d" % len(items))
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


def samples():
    for p in sorted(glob.glob(os.path.join(ROOT, "**", "*.amr"), recursive=True)):
        try:
            z = zipfile.ZipFile(p)
        except Exception:
            # 非 zip，按裸 js.bin 试
            d = open(p, "rb").read()
            if d[:1] == b"\x01":
                yield os.path.basename(p), d
            continue
        for n in z.namelist():
            if n.endswith(".js.bin"):
                yield "%s::%s" % (os.path.basename(p), n), z.read(n)
    for p in sorted(glob.glob(os.path.join(ROOT, "work", "**", "*.js.bin"), recursive=True)):
        yield os.path.relpath(p, ROOT), open(p, "rb").read()


n_mod = n_ok = n_bad = 0
tot_atoms = 0
fails = []
per_file_atoms = {}
for label, d in samples():
    n_mod += 1
    try:
        items, end, cnt = parse_std(d)
        enc = encode(items)
        if enc == d[:len(enc)] and len(enc) == end:
            n_ok += 1
            tot_atoms += len(items)
            per_file_atoms[label] = len(items)
        else:
            n_bad += 1
            fails.append((label, len(enc), end))
    except Exception as e:
        n_bad += 1
        fails.append((label, "EXC", str(e)))

print("扫描模块 %d 个｜逐字节还原成功 %d｜失败 %d" % (n_mod, n_ok, n_bad))
print("成功模块合计 atom: %d" % tot_atoms)
if fails:
    print("\n失败清单（前 20）:")
    for f in fails[:20]:
        print("  ", f)
