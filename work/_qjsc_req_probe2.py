import os, re, subprocess, tempfile, json, sys

QJSC = r'E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe'
OUT = r'E:\A CODING\LoliCVi\work\_probe_bins'
os.makedirs(OUT, exist_ok=True)

CASES = {
    'req': "var m=null;\ntry{m=require('global');}catch(e){m=null;}\nconsole.log(m?1:0);\n",
    'req_ctor': ("var m=null;\ntry{m=require('global');}catch(e){m=null;}\n"
                 "var G=(m&&m.default)||m||null;\n"
                 "var inst=null;\n"
                 "if(G&&G.Global&&typeof G.Global==='function'){inst=new G.Global();}\n"
                 "console.log(inst?1:0);\n"),
    'imp': "import gm from 'global';\nconsole.log(gm?1:0);\n",
}


def build(src, tag, extra):
    d = tempfile.mkdtemp(prefix='pb_' + tag + '_')
    p = os.path.join(d, 't.js')
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        f.write(src)
    r = subprocess.run([QJSC, '-m'] + extra + ['-N', 'tst', '-o', 't.js.c', '-c', 't.js'],
                       cwd=d, capture_output=True)
    c = os.path.join(d, 't.js.c')
    data = b''
    if os.path.exists(c):
        txt = open(c, encoding='latin-1').read()
        m = re.search(r'const uint8_t\s+\w+\[\d+\]\s*=\s*\{(.*?)\};', txt, re.S)
        if m:
            data = bytes(int(x, 16) for x in re.findall(r'0x([0-9a-fA-F]{2})', m.group(1)))
    if data:
        open(os.path.join(OUT, tag + '.bin'), 'wb').write(data)
    print('%-10s rc=%d bytes=%d  stderr=%s' % (tag, r.returncode, len(data),
                                               r.stderr.decode('utf-8', 'replace').strip()[:120]))
    return data


for tag, src in CASES.items():
    build(src, tag, [])

print()
print('--- atoms of each ---')
sys.path.insert(0, r'E:\A CODING\LoliCVi\tools\analyze')
for tag in CASES:
    p = os.path.join(OUT, tag + '.bin')
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        print(tag, 'no bin')
        continue
    subprocess.run([sys.executable, r'E:\A CODING\LoliCVi\tools\analyze\qjs_atoms_v2.py',
                    p, '--json', p + '.json'], capture_output=True)
    jp = p + '.json'
    if os.path.exists(jp):
        atoms = json.load(open(jp, encoding='utf-8'))
        k = list(atoms.keys())[0]
        print(tag, '->', atoms[k])
