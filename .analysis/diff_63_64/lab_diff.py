import os, re
D = r'E:\A CODING\LoliCVi\.analysis\diff_63_64'
a = open(os.path.join(D, 'assets_runtime_loli-frame-lab.63'), 'rb').read()
b = open(os.path.join(D, 'assets_runtime_loli-frame-lab.64'), 'rb').read()
print('len', len(a), len(b))
diffs = [i for i in range(min(len(a), len(b))) if a[i] != b[i]]
print('diff bytes =', len(diffs))
if diffs:
    print('first..last =', diffs[0], '..', diffs[-1])
    lo, hi = diffs[0], diffs[-1]
    s, e = max(0, lo-48), min(len(a), hi+49)
    def asc(x):
        return ''.join(chr(c) if 32 <= c < 127 else '.' for c in x[s:e])
    print('ascii63:', asc(a))
    print('ascii64:', asc(b))
    # contiguous diff runs
    runs = []
    st = diffs[0]; prev = diffs[0]
    for i in diffs[1:]:
        if i - prev > 1:
            runs.append((st, prev)); st = i
        prev = i
    runs.append((st, prev))
    print('runs (count=%d):' % len(runs))
    for (x, y) in runs[:40]:
        sa, ea = max(0, x-24), min(len(a), y+25)
        g = lambda buf: ''.join(chr(c) if 32 <= c < 127 else '.' for c in buf[sa:ea])
        print('  ', x, y, 'len', y-x+1)
        print('     63:', g(a))
        print('     64:', g(b))
# version strings
for pat in [rb'0\.5\.\d+', rb'version[^\x00]{0,30}']:
    for name, buf in [('63', a), ('64', b)]:
        m = re.findall(pat, buf)
        print(name, pat, sorted(set(m))[:20])
