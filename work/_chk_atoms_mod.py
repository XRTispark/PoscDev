import json
atoms = json.load(open(r'E:\A CODING\LoliCVi\work\_rp2156_atoms.json', encoding='utf-8'))['app.js.bin']

for i, a in enumerate(atoms):
    if a in ('global', 'bridge', 'fs', 'storage', 'http', 'jsapi') or a.startswith('global') or 'global' in a:
        print('[%4d] %r' % (i, a))

print('---- first 40 atoms ----')
for i in range(0, 40):
    print('[%4d] %r' % (i, atoms[i]))
