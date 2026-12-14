import json

ours = json.load(open(r'E:\A CODING\LoliCVi\work\_ours_atoms.json', encoding='utf-8'))['index.js.bin']
off = json.load(open(r'E:\A CODING\LoliCVi\work\_rp2156_atoms.json', encoding='utf-8'))['app.js.bin']

print('ours atoms', len(ours), 'official atoms', len(off))

def find(atoms, needle):
    return [(i, a) for i, a in enumerate(atoms) if needle in a]

for n in ['global', 'Global', 'startTextEdit', 'textEditFinished', 'apolloTextEditClosed',
          'bridge', 'editConfirmed', '"text"', 'ime']:
    print('%-22s ours=%-30s official=%s' % (n, find(ours, n)[:4], find(off, n)[:4]))
