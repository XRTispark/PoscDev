# -*- coding: utf-8 -*-
"""QuickJS v1 atom 表解析 + 简单查询工具。"""
import sys, re, zipfile

def leb(d, i):
    v = 0; s = 0
    while True:
        b = d[i]; i += 1
        v |= (b & 0x7f) << s
        if not (b & 0x80): return v, i
        s += 7

def atoms(d):
    assert d[0] == 1, d[:1]
    n, i = leb(d, 1)
    out = []
    for _ in range(n):
        v, i = leb(d, i)
        w = v & 1; k = v >> 1
        b = d[i:i + (k * 2 if w else k)]; i += len(b)
        out.append(b.decode('utf-16-le' if w else 'utf-8', 'replace'))
    return out

if __name__ == '__main__':
    base = sys.argv[1]
    kw = sys.argv[2] if len(sys.argv) > 2 else None
    z = zipfile.ZipFile(base)
    for n in z.namelist():
        if not n.endswith('.js.bin'): continue
        ats = atoms(z.read(n))
        if kw is None:
            print(n, len(ats))
        else:
            hits = [a for a in ats if kw in a]
            if hits:
                print('==', n)
                for h in hits[:40]: print('   ', h[:160])
