import json
atoms = json.load(open(r'E:\A CODING\LoliCVi\work\_rp2156_atoms.json', encoding='utf-8'))['app.js.bin']

def show(a, b, label):
    print('=== %s [%d..%d] ===' % (label, a, b))
    for i in range(a, min(b, len(atoms))):
        print('  [%4d] %r' % (i, atoms[i]))

show(930, 1000, 'IME atoms')
print()
show(1355, 1420, 'selfCheck + startTextEdit atoms')
print()
show(1650, 1675, 'TIMEOUT atoms')
