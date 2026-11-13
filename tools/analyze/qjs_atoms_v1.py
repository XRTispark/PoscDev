# -*- coding: utf-8 -*-
"""v1 字节码 atom 表解析器 —— 续位用 0x80，数据用 b>>1。

关键修正（本轮破解）：
    QuickJS 定制版的 ULEB128 是：
        b & 0x80 == 1  -> 还有后续字节
        (b >> 1)       -> 本段 7 位数据
    即「续位看最高位，数据取低 7 位右移 1」。

    之前的错误是把续位判成 b & 0x01，导致 0x25（=0b00100101）被误判为续位。
    实测 0x25 应得 18（18 码元 = 36 字节 UTF-16 = '随机 Pixiv 插画（含作品信息）'），
    下一个 atom 恰好落在 0x204 的 'desc'，完全吻合。
"""
import io
import sys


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


def is_ascii(raw):
    return bool(raw) and all(0x20 <= b < 0x7f or b in (9, 10, 13) for b in raw)


def parse(d):
    assert d[0] == 0x01, 'version=0x%02x' % d[0]
    cnt, pos = leb(d, 1)
    atoms = []
    for k in range(cnt):
        st = pos
        try:
            ln, pos = leb(d, pos)
        except IndexError:
            return atoms, st, 'len越界', cnt
        if ln <= 0:
            return atoms, st, 'len=%d' % ln, cnt

        narrow = d[pos:pos + ln]
        if len(narrow) < ln:
            return atoms, st, '窄数据不足', cnt

        if is_ascii(narrow):
            atoms.append(narrow.decode('ascii'))
            pos += ln
        else:
            wide = d[pos:pos + ln * 2]
            if len(wide) < ln * 2:
                return atoms, st, '宽数据不足', cnt
            try:
                atoms.append(wide.decode('utf-16-le'))
            except UnicodeDecodeError:
                return atoms, st, '宽解码失败', cnt
            pos += ln * 2
    return atoms, pos, 'OK', cnt


def main():
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else None
    d = open(src, 'rb').read()
    atoms, end, status, cnt = parse(d)
    print('%s' % src)
    print('  文件 %d B  声明 count=%d  实得 %d  状态=%s  表尾 0x%x  剩余 %d B'
          % (len(d), cnt, len(atoms), status, end, len(d) - end))
    if atoms:
        print('  前 6: %r' % atoms[:6])
        print('  后 4: %r' % atoms[-4:])
    if dst:
        with io.open(dst, 'w', encoding='utf-8') as f:
            for k, t in enumerate(atoms):
                f.write('%4d\t%s\n' % (k, t))


if __name__ == '__main__':
    main()
