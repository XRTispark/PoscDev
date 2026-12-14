import json
atoms = json.load(open(r'E:\A CODING\LoliCVi\work\_rp2156_atoms.json', encoding='utf-8'))['app.js.bin']

print('=== exact reprs 1394..1412 ===')
for i in range(1394, 1413):
    print('  [%4d] %r' % (i, atoms[i]))

print()
print('=== distinct inputType-ish atoms ===')
for i, a in enumerate(atoms):
    if 'Preferred' in a or 'ZhCn' in a or 'ZhCN' in a:
        print('  [%4d] %r  len=%d' % (i, a, len(a)))

print()
print('=== 880..915 (compat/global ctor) ===')
for i in range(880, 916):
    print('  [%4d] %r' % (i, atoms[i]))
