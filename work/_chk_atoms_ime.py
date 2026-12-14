import json
atoms = json.load(open(r'E:\A CODING\LoliCVi\work\_rp2156_atoms.json', encoding='utf-8'))['app.js.bin']

needles = ['textEdit', 'TextEdit', 'IME', 'ime', 'input', 'Input', 'confirm', 'Confirm',
           'cancel', 'Cancel', 'value', 'text', 'result', 'uuid', 'apollo', 'global', 'Global',
           'startText', 'showTextEdit', 'registerText']

for n in needles:
    hits = [(i, a) for i, a in enumerate(atoms) if n in a]
    if hits:
        print('== %r (%d) ==' % (n, len(hits)))
        for i, a in hits[:18]:
            print('   [%4d] %r' % (i, a))
