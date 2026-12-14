import zipfile, sys, os

A = r'E:\A CODING\LoliCVi\releases\x7p\8001687764241362.0_5_63.amr'
B = r'E:\A CODING\LoliCVi\releases\x7p\8001687764241362.0_5_64.amr'
OUT = r'E:\A CODING\LoliCVi\.analysis\diff_63_64'

for name in ['assets/runtime/loli-frame-lab', 'index.js.bin']:
    with zipfile.ZipFile(A) as za, zipfile.ZipFile(B) as zb:
        a = za.read(name); b = zb.read(name)
    print(f'[{name}] len a={len(a)} b={len(b)}')
    diffs = [i for i in range(min(len(a), len(b))) if a[i] != b[i]]
    print(f'  diff bytes = {len(diffs)}')
    if diffs:
        print(f'  first..last = {diffs[0]} .. {diffs[-1]}')
        lo, hi = diffs[0], diffs[-1]
        s = max(0, lo-32); e = min(len(a), hi+33)
        def asc(x): return ''.join(chr(c) if 32 <= c < 127 else '.' for c in x[s:e])
        print('  ascii63:', asc(a))
        print('  ascii64:', asc(b))
        # printable strings near diffs (version-like)
    with open(os.path.join(OUT, name.replace('/', '_') + '.63'), 'wb') as f: f.write(a)
    with open(os.path.join(OUT, name.replace('/', '_') + '.64'), 'wb') as f: f.write(b)
