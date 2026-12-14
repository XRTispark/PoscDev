# -*- coding: utf-8 -*-
"""调试 atom 表解析：在失败点附近打印原始字节，尝试两种宽窄判定。"""
import os

P = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591\app.js.bin"
d = open(P, "rb").read()


def leb(d, i):
    v = 0
    s = 0
    while True:
        b = d[i]; i += 1
        v |= (b >> 1) << s
        if not (b & 0x80):
            break
        s += 7
    return v, i


def is_ascii(raw):
    return bool(raw) and all(0x20 <= b < 0x7f or b in (9, 10, 13) for b in raw)


cnt, pos = leb(d, 1)
print("count =", cnt, "pos", pos)

atoms = []
for k in range(cnt):
    st = pos
    ln, pos = leb(d, pos)
    narrow = d[pos:pos + ln]
    if is_ascii(narrow):
        atoms.append(narrow.decode("ascii")); pos += ln
    else:
        wide = d[pos:pos + ln * 2]
        try:
            s = wide.decode("utf-16-le")
        except UnicodeDecodeError as e:
            print("FAIL at atom #%d, off=0x%x, ln=%d, narrow=%r" % (k, st, ln, narrow[:40]))
            print("  context:", d[st - 40:st + 60].hex())
            print("  ascii ctx:", d[st - 40:st + 60])
            break
        atoms.append(s); pos += ln * 2

print("parsed", len(atoms))
print("last 10:", atoms[-10:])
print("end pos", hex(pos), "remaining", len(d) - pos)
