# -*- coding: utf-8 -*-
"""从 QuickJS 字节码中提取可读字符串（ASCII 与 UTF-16LE 双通道）。

不依赖严格的 atom 表解析，对任何版本都可用。
"""
import sys, io, re

ASCII_MIN = 3
UTF16_MIN = 3


def is_printable_ascii(b):
    return 32 <= b < 127 or b in (9, 10, 13)


def extract_ascii(d):
    out = []
    cur = bytearray()
    for b in d:
        if is_printable_ascii(b):
            cur.append(b)
        else:
            if len(cur) >= ASCII_MIN:
                out.append((cur_start[0], cur.decode('ascii')))
            cur = bytearray()
            cur_start[0] = None
        if cur and cur_start[0] is None:
            pass
    return out


def extract_ascii2(d):
    out = []
    i = 0
    n = len(d)
    while i < n:
        if is_printable_ascii(d[i]):
            st = i
            while i < n and is_printable_ascii(d[i]):
                i += 1
            if i - st >= ASCII_MIN:
                out.append((st, d[st:i].decode('ascii')))
        else:
            i += 1
    return out


def extract_utf16(d):
    """找 UTF-16LE 文本：可打印字符后跟 \\x00。"""
    out = []
    i = 0
    n = len(d) - 1
    while i < n:
        # 起点要求：d[i] 可打印 且 d[i+1]==0
        if is_printable_ascii(d[i]) and d[i + 1] == 0:
            st = i
            buf = bytearray()
            while i + 1 < n and d[i + 1] == 0 and (is_printable_ascii(d[i]) or d[i] >= 0x80):
                buf.append(d[i])
                i += 2
            if len(buf) >= UTF16_MIN:
                try:
                    s = bytes(buf).decode('utf-8')
                except UnicodeDecodeError:
                    s = bytes(buf).decode('utf-8', 'replace')
                out.append((st, s))
        else:
            i += 1
    return out


def main():
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else 'strings.txt'
    d = open(src, 'rb').read()

    a = extract_ascii2(d)
    u = extract_utf16(d)
    print('文件大小      : %d B' % len(d))
    print('ASCII 串      : %d 条' % len(a))
    print('UTF-16 串     : %d 条' % len(u))

    seen = set()
    merged = []
    for off, s in sorted(a + u, key=lambda x: x[0]):
        key = s.strip()
        if len(key) < 2:
            continue
        if key in seen:
            continue
        seen.add(key)
        merged.append((off, s))

    print('去重合并后    : %d 条' % len(merged))
    with io.open(dst, 'w', encoding='utf-8') as f:
        for off, s in merged:
            f.write('0x%06x\t%s\n' % (off, s))
    print('已写出:', dst)


if __name__ == '__main__':
    main()
