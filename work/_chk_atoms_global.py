import json
atoms = json.load(open(r'E:\A CODING\LoliCVi\work\_rp2156_atoms.json', encoding='utf-8'))['app.js.bin']
ours = json.load(open(r'E:\A CODING\LoliCVi\work\_ours_atoms.json', encoding='utf-8'))['index.js.bin']

print('official exact "global":', [i for i, a in enumerate(atoms) if a == 'global'])
print('official exact "Global":', [i for i, a in enumerate(atoms) if a == 'Global'])
print('ours exact "global"    :', [i for i, a in enumerate(ours) if a == 'global'])
print('ours exact "Global"    :', [i for i, a in enumerate(ours) if a == 'Global'])

print()
print('official first 60 atoms:')
for i in range(60):
    print('  [%4d] %r' % (i, atoms[i]))
