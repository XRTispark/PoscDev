# -*- coding: utf-8 -*-
"""提取 v1.7.9 函数体里的常量池字符串（cpool）。

atom 表结束后，函数体开头是常量池：一串 [leb len][data]，直到遇到非字符串条目。
把这些字符串全部导出，能反推出 API 用法、字段名、UI 文案。
"""
import io
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

SRC = r'E:\A CODING\LoliCVi\work\device_randomimage2\app.js.bin'
OUT = r'E:\A CODING\LoliCVi\work\rp179_cpool.txt'


def leb(d, i):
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


def parse_atoms(d):
    cnt, pos = leb(d, 1)
    atoms = []
    for k in range(cnt):
        ln, pos = leb(d, pos)
        raw = d[pos:pos + ln]
        if raw and all(0x20 <= b < 0x7f or b in (9, 10, 13) for b in raw):
            atoms.append(raw.decode('ascii'))
            pos += ln
        else:
            wide = d[pos:pos + ln * 2]
            atoms.append(wide.decode('utf-16-le', 'replace'))
            pos += ln * 2
    return atoms, pos


def readable(raw):
    if not raw:
        return False
    ctrl = sum(1 for b in raw if b < 0x20 and b not in (9, 10, 13))
    return ctrl == 0


def main():
    d = open(SRC, 'rb').read()
    atoms, pos = parse_atoms(d)

    f = io.open(OUT, 'w', encoding='utf-8')
    f.write('atom 表结束 0x%x，之后按 [len][data] 提取字符串\n\n' % pos)

    items = []
    while pos < len(d):
        st = pos
        try:
            ln, pos = leb(d, pos)
        except IndexError:
            break
        if ln <= 0 or ln > 4000:
            f.write('在 0x%x 处停止（len=%d 不合理）\n' % (st, ln))
            pos = st
            break

        # 窄串优先
        narrow = d[pos:pos + ln]
        if len(narrow) == ln and readable(narrow):
            try:
                s = narrow.decode('ascii')
                items.append((st, 'n', s))
                pos += ln
                continue
            except UnicodeDecodeError:
                pass

        # 宽串
        wide = d[pos:pos + ln * 2]
        if len(wide) == ln * 2:
            try:
                s = wide.decode('utf-16-le')
                if all(ord(c) >= 0x20 or c in '\r\n\t' for c in s):
                    items.append((st, 'w', s))
                    pos += ln * 2
                    continue
            except UnicodeDecodeError:
                pass

        f.write('在 0x%x 处停止（len=%d 无法解出字符串）\n' % (st, ln))
        pos = st
        break

    f.write('共提取 %d 条，结束于 0x%x，剩余 %d B 为指令流\n\n'
            % (len(items), pos, len(d) - pos))

    for off, kind, s in items:
        f.write('0x%06x %s %s\n' % (off, kind, s))

    f.close()
    print('written %s  (%d 条, 剩余 %d B)' % (OUT, len(items), len(d) - pos))


if __name__ == '__main__':
    main()
