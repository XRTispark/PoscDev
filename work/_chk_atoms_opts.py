import json
atoms = json.load(open(r'E:\A CODING\LoliCVi\work\_rp2156_atoms.json', encoding='utf-8'))['app.js.bin']

for n in ['placeholder', 'autofocus', 'showCursor', 'multiLines', 'closeTextEdit',
          'allowUrl', 'allowText', 'maxlength', 'enterButtonText', 'editConfirmed',
          'edit', 'softInput', 'keyboard', 'inputMethod']:
    hits = [i for i, a in enumerate(atoms) if n in a]
    print('%-16s %s' % (n, hits[:12] if hits else '-'))

print()
print('total atoms', len(atoms))
