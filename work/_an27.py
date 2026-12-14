# -*- coding: utf-8 -*-
"""逐步跟踪：wide 标志模型在哪里失配，打印现场。"""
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
        if s > 28:
            return -1, i
    return v, i


cnt, pos = leb(d, 1)
print("cnt", cnt, "pos", pos)
for k in range(cnt):
    st = pos
    raw, pos = leb(d, pos)
    wide = raw & 1
    n = raw >> 1
    if n == 0:
        continue
    need = n * 2 if wide else n
    if pos + need > len(d):
        print("OUT OF RANGE at atom #%d off=0x%x raw=%d wide=%d n=%d need=%d pos=0x%x" %
              (k, st, raw, wide, n, need, pos))
        print("  ctx:", d[st - 30:st + 40])
        print("  hex:", d[st - 30:st + 40].hex())
        break
    s = d[pos:pos + need].decode("utf-16-le" if wide else "latin-1")
    pos += need
    if k > 100 and k < 130 or k < 5:
        print("%4d raw=%-6d wide=%d n=%-4d %r" % (k, raw, wide, n, s[:50]))
else:
    print("all parsed, end 0x%x" % pos)
