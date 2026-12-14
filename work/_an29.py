# -*- coding: utf-8 -*-
"""v1 atom 表 —— 标准 LEB128，value=(n<<1)|wide。

对比两种 LEB 读法，找出能干净走到表尾的那一种。
"""
P = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591\app.js.bin"
d = open(P, "rb").read()


def leb_std(d, i):
    v = 0; s = 0
    while True:
        b = d[i]; i += 1
        v |= (b & 0x7f) << s
        if not (b & 0x80):
            break
        s += 7
        if s > 35:
            raise ValueError("leb too long")
    return v, i


def leb_shift(d, i):
    v = 0; s = 0
    while True:
        b = d[i]; i += 1
        v |= (b >> 1) << s
        if not (b & 0x80):
            break
        s += 7
        if s > 35:
            raise ValueError("leb too long")
    return v, i


def try_parse(d, leb, name):
    print("\n### %s ###" % name)
    try:
        cnt, pos = leb(d, 1)
    except Exception as e:
        print("  count fail", e); return
    print("  count =", cnt)
    atoms = []
    try:
        for k in range(cnt):
            v, pos = leb(d, pos)
            wide = v & 1
            n = v >> 1
            if n == 0:
                atoms.append(""); continue
            need = n * 2 if wide else n
            raw = d[pos:pos + need]
            if len(raw) < need:
                print("  truncated at atom #%d (needed %d got %d)" % (k, need, len(raw)))
                break
            atoms.append(raw.decode("utf-16-le") if wide else raw.decode("latin-1"))
            pos += need
    except UnicodeDecodeError as e:
        print("  decode fail at atom #%d: %s" % (k, e))
    print("  parsed %d  end 0x%x  remaining %d" % (len(atoms), pos, len(d) - pos))
    print("  head:", atoms[:6])
    print("  tail:", [a[:40] for a in atoms[-4:]])
    return atoms


try_parse(d, leb_std, "standard LEB (b & 0x7f)")
try_parse(d, leb_shift, "shift LEB (b >> 1)")
