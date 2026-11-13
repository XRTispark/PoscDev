# -*- coding: utf-8 -*-
"""QuickJS 字节码原子表提取。

注意：仅对 bytecode version >= 2 有效（QuickJS 2020-07-05 及之后）。
设备上的老版本字节码（version 1，如 app.js.bin）宽字符串编码不同，请用 qjs_strings.py。

格式要点（quickjs.c bc_put_atom / bc_get_atom）：
    u8      bc_version
    leb128  atom_count
    atom_count × (leb128 len, bytes)
        其中 len 为 UTF-16 码元数；若所有字节 <= 0xFF 则按字节存储，
        QuickJS 用 "atom 长度 <= 每字节 0xff" 的方式区分，见 atom 表写入逻辑。
    之后是函数体。
"""
import sys, io


def leb(d, i):
    v = 0
    s = 0
    while True:
        b = d[i]
        i += 1
        v |= (b >> 1) << s
        if not (b & 1):
            break
        s += 7
    return v, i


def parse(d):
    assert d[0] == 1, 'bytecode version %d (expected 1)' % d[0]
    i = 1
    n, i = leb(d, i)
    atoms = []
    for k in range(n):
        ln, i = leb(d, i)
        raw = d[i:i + ln]
        i += ln
        atoms.append(raw)
    return atoms, i, d[0]


def decode_atom(raw):
    """QuickJS 的 atom 用 UTF-8 存放（宽字符串会被转 UTF-8 后再插零）。"""
    try:
        t = raw.decode('utf-8')
        if '\x00' in t:
            # 宽字符串残留：交替的 \x00
            try:
                t2 = raw.decode('utf-16-le')
                t2 = t2.rstrip('\x00')
                if t2 and all(ord(c) >= 0x20 or c in '\r\n' for c in t2):
                    return t2
            except UnicodeDecodeError:
                pass
        return t
    except UnicodeDecodeError:
        return raw.decode('utf-8', 'backslashreplace')


def main():
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else 'atoms.txt'
    d = open(src, 'rb').read()
    atoms, end, ver = parse(d)
    print('bytecode version : %d' % ver)
    print('文件大小         : %d B' % len(d))
    print('原子数量         : %d' % len(atoms))
    print('原子表结束偏移   : 0x%x (%d)，剩余 %d B 为函数体' % (end, end, len(d) - end))
    bad = sum(1 for a in atoms if b'\x00' in a)
    print('含 NUL 的原子    : %d' % bad)
    print()
    with io.open(dst, 'w', encoding='utf-8') as f:
        for k, a in enumerate(atoms):
            f.write('%5d\t%s\n' % (k, decode_atom(a)))
    print('已写出:', dst)


if __name__ == '__main__':
    main()
