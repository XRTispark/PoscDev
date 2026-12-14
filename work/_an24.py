# -*- coding: utf-8 -*-
"""测试 atom 表更稳健的窄/宽判定：以长度后首字节是否为 0x00 决定宽字符。"""
import os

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
print("count", cnt)

atoms = []
fails = []
for k in range(cnt):
    st = pos
    ln, p = leb(d, pos)
    if ln < 0 or ln > 3000 or p >= len(d):
        fails.append((k, st, "len=%d" % ln)); break
    # 判定：长度后的第一个字节是 0x00 → UTF-16LE 宽字符串
    wide = ln > 0 and p < len(d) and d[p] == 0x00
    if wide:
        raw = d[p:p + ln * 2]
        if len(raw) < ln * 2:
            fails.append((k, st, "宽不足")); break
        try:
            s = raw.decode("utf-16-le")
        except UnicodeDecodeError as e:
            fails.append((k, st, "宽解码 %s" % e)); break
        atoms.append(s); pos = p + ln * 2
    else:
        raw = d[p:p + ln]
        if len(raw) < ln:
            fails.append((k, st, "窄不足")); break
        try:
            s = raw.decode("latin-1")
        except Exception as e:
            fails.append((k, st, str(e))); break
        atoms.append(s); pos = p + ln

print("parsed", len(atoms), "fail", fails[:3])
if atoms:
    print("head:", atoms[:6])
    print("tail 25:", [a[:40] for a in atoms[-25:]])
print("end pos 0x%x, remaining %d" % (pos, len(d) - pos))
