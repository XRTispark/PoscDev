import json
off = json.load(open(r'E:\A CODING\LoliCVi\work\_rp2156_atoms.json', encoding='utf-8'))
print('modules:', list(off.keys()))
atoms = off['app.js.bin']

for kw in ['yuki', 'Yuki', 'YUKI']:
    hits = [(i, a) for i, a in enumerate(atoms) if kw in a]
    print('%s -> %d hits' % (kw, len(hits)))
    for i, a in hits[:40]:
        print('   [%4d] %r' % (i, a))
