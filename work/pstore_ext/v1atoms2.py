"""v1 字节码 atom 表解析（正确版）。

格式（见 docs/v1字节码格式破解成功.md）：
    u8 version = 0x01
    <leb128> atom_count
    repeat atom_count:
        <leb128 len>
        若全为可打印 ASCII -> UTF-8，消费 len 字节
        否则               -> UTF-16LE，消费 len*2 字节

leb128：数据 = (b>>1)<<s，续位看 b & 0x80。
"""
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


def parse_atoms(path):
    d = open(path, "rb").read()
    assert d[0] == 0x01, "not v1: %r" % d[0]
    count, pos = leb(d, 1)
    atoms = []
    for _ in range(count):
        ln, pos = leb(d, pos)
        chunk = d[pos:pos + ln]
        if all(0x20 <= c < 0x7f for c in chunk):
            atoms.append(chunk.decode("ascii"))
            pos += ln
        else:
            atoms.append(chunk.decode("utf-16-le", "replace"))
            pos += ln * 2
    return count, atoms, pos, len(d)


if __name__ == "__main__":
    for p in sys.argv[1:]:
        n, atoms, pos, size = parse_atoms(p)
        print("== %s  count=%d parsed=%d tail_at=0x%x size=%d" % (p, n, len(atoms), pos, size))
        for i, a in enumerate(atoms):
            print("%4d %r" % (i, a))
