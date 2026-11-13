# -*- coding: utf-8 -*-
"""
解析 Framelab（有道词典笔 miniapp）自定义字节码容器：
  [0x01 tag] [LEB128 atom_count] [atom: LEB128(len<<1|is_utf16) + bytes] ...
atom 的字符串字节：
  is_utf16=1 -> UTF-16LE（高字节在前？实测为 LE）
  is_utf16=0 -> ASCII/UTF-8

用法:
  python tools/analyze/amr_atoms.py <dir_or_amr> [--json out.json]
"""
import sys, os, json, struct

def leb128(d, i):
    v = 0; shift = 0
    while True:
        b = d[i]; i += 1
        v |= (b & 0x7F) << shift
        if not (b & 0x80):
            return v, i
        shift += 7
        if shift > 35:
            raise ValueError('leb128 too long at %x' % i)

def parse_atoms(d):
    assert d[0] == 0x01, 'tag 不是 0x01: %02x' % d[0]
    n, i = leb128(d, 1)
    atoms = []
    for _ in range(n):
        if i >= len(d):
            break
        v, i = leb128(d, i)
        nchars = v >> 1
        wide = v & 1
        blen = nchars * 2 if wide else nchars
        raw = d[i:i + blen]
        i += blen
        try:
            s = raw.decode('utf-16-le') if wide else raw.decode('utf-8')
        except Exception:
            s = raw.decode('latin-1')
        atoms.append((s, wide, i - blen))
    return atoms, i, n

def dump(path):
    d = open(path, 'rb').read()
    try:
        atoms, body, n = parse_atoms(d)
    except Exception as e:
        print('  !! %s: %s' % (os.path.basename(path), e))
        return None
    print('=' * 78)
    print('%s  size=%d  atoms=%d  atom_table_end=0x%x (%.1f%%)  body=%d B' % (
        os.path.basename(path), len(d), n, body, body * 100.0 / len(d), len(d) - body))
    return atoms, len(d), body

if __name__ == '__main__':
    target = sys.argv[1] if len(sys.argv) > 1 else '.'
    out = None
    if '--json' in sys.argv:
        out = sys.argv[sys.argv.index('--json') + 1]

    files = []
    if os.path.isdir(target):
        for f in sorted(os.listdir(target)):
            if f.endswith('.js.bin'):
                files.append(os.path.join(target, f))
    else:
        files = [target]

    all_atoms = {}
    for f in files:
        r = dump(f)
        if not r:
            continue
        atoms, size, body = r
        all_atoms[os.path.basename(f)] = [a[0] for a in atoms]
        print('  first 40 atoms:')
        for s, wide, off in atoms[:40]:
            print('    %-46r %s' % (s[:60], 'utf16' if wide else ''))
        if len(atoms) > 40:
            print('    ... (%d more)' % (len(atoms) - 40))

    if out:
        json.dump(all_atoms, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('\n写入 %s (%d 个文件)' % (out, len(all_atoms)))
