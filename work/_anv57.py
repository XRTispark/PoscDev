import json,io
d=json.load(io.open(r'work\_rp2156_atoms_v2.json',encoding='utf-8'))
print(type(d), list(d)[:6] if isinstance(d,dict) else len(d))
