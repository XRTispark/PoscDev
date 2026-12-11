# -*- coding: utf-8 -*-
"""深度勘察 v1.7.9 字节码：atom 表 + 函数体结构 + 所有可提取的语义线索。

目标：为「完全还原」提供依据 —— 需要知道
  1. 完整的 atom 表（已验证 449 个）
  2. 函数体的大小与嵌套函数数量
  3. 每个函数的 atom 引用（能反推它在用什么 API/字段）
  4. 常量池内容
"""
import io
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

SRC = r'E:\A CODING\LoliCVi\work\device_randomimage2\app.js.bin'
OUT = r'E:\A CODING\LoliCVi\work\rp179_deep.txt'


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


def main():
    d = open(SRC, 'rb').read()
    atoms, body_start = parse_atoms(d)
    body = d[body_start:]

    f = io.open(OUT, 'w', encoding='utf-8')
    f.write('文件 %d B\n' % len(d))
    f.write('atom %d 个，表结束 0x%x\n' % (len(atoms), body_start))
    f.write('函数体 %d B (0x%x)\n\n' % (len(body), len(body)))

    # 函数体前 200 字节
    f.write('=== 函数体前 200 字节 ===\n')
    for off in range(0, min(200, len(body)), 16):
        c = body[off:off + 16]
        f.write('%06x  %-48s %s\n' % (
            body_start + off, c.hex(' '),
            ''.join(chr(b) if 32 <= b < 127 else '.' for b in c)))
    f.write('\n')

    # 统计 opcode 分布
    from collections import Counter
    cnt = Counter(body)
    f.write('=== 字节频次 top 30 ===\n')
    for b, n in cnt.most_common(30):
        f.write('  0x%02x  %6d\n' % (b, n))
    f.write('\n')

    # atom 表全文
    f.write('=== 全部 atom ===\n')
    for i, a in enumerate(atoms):
        f.write('%4d\t%s\n' % (i, a))

    f.close()
    print('written', OUT)
    print('atom=%d body=%d B' % (len(atoms), len(body)))


if __name__ == '__main__':
    main()
