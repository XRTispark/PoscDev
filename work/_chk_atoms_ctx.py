import json
atoms = json.load(open(r'E:\A CODING\LoliCVi\work\_rp2156_atoms.json', encoding='utf-8'))['app.js.bin']

def show(a, b):
    for i in range(a, min(b, len(atoms))):
        print('  [%4d] %r' % (i, atoms[i]))

print('=== 470..510 (text/json:value region) ===')
show(470, 512)
print()
print('=== 1120..1135 (json:value) ===')
show(1120, 1140)
print()
print('=== 940..975 detail ===')
show(940, 976)
