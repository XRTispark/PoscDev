import os, re, subprocess, tempfile, json, sys

QJSC = r'E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe'
OUT = r'E:\A CODING\LoliCVi\work\_probe_bins'
os.makedirs(OUT, exist_ok=True)
ANALYZER = r'E:\A CODING\LoliCVi\tools\analyze\qjs_atoms_v2.py'

CASES = [
    ('imp_Mglobal', "import gm from 'global';\nconsole.log(gm?1:0);\n", ['-M', 'global']),
    ('imp_Mglobal_ctor',
     "import gm from 'global';\nvar G=gm||null;\nvar inst=null;\nif(G&&G.Global&&typeof G.Global==='function'){inst=new G.Global();}\nconsole.log(inst?1:0);\n",
     ['-M', 'global']),
    ('imp_Mglobal_bridge',
     "import bridge from 'bridge';\nimport gm from 'global';\nconsole.log(bridge,gm);\n",
     ['-M', 'global', '-M', 'bridge']),
]


def atoms_of(path):
    if not os.path.exists(path):
        return None
    jp = path + '.json'
    subprocess.run([sys.executable, ANALYZER, path, '--json', jp], capture_output=True)
    if not os.path.exists(jp):
        return None
    d = json.load(open(jp, encoding='utf-8'))
    return d[list(d.keys())[0]]


for tag, src, extra in CASES:
    d = tempfile.mkdtemp(prefix='pb2_' + tag + '_')
    p = os.path.join(d, 't.js')
    open(p, 'w', encoding='utf-8', newline='\n').write(src)
    r = subprocess.run([QJSC, '-m'] + extra + ['-N', 'tst', '-o', 't.js.c', '-c', 't.js'],
                       cwd=d, capture_output=True)
    data = b''
    c = os.path.join(d, 't.js.c')
    if os.path.exists(c):
        txt = open(c, encoding='latin-1').read()
        m = re.search(r'const uint8_t\s+\w+\[\d+\]\s*=\s*\{(.*?)\};', txt, re.S)
        if m:
            data = bytes(int(x, 16) for x in re.findall(r'0x([0-9a-fA-F]{2})', m.group(1)))
    out = os.path.join(OUT, tag + '.bin')
    if data:
        open(out, 'wb').write(data)
    print('%-22s rc=%d bytes=%-5d err=%s' % (tag, r.returncode, len(data),
                                             r.stderr.decode('utf-8', 'replace').strip()[:100]))
    a = atoms_of(out) if data else None
    if a:
        print('   atoms[%d] = %s' % (len(a), a[:14]))
        print('   exact "global":', [i for i, x in enumerate(a) if x == 'global'])
