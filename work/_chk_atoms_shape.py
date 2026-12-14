import json, re
d = json.load(open(r'E:\A CODING\LoliCVi\work\_rp2156_atoms.json', encoding='utf-8'))
m = d['app.js.bin']
print('type', type(m), 'len', len(m))
if isinstance(m, dict):
    items = list(m.items())[:5]
    print('sample', items)
else:
    print('sample', m[:5])
