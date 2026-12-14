# -*- coding: utf-8 -*-
import json
a=json.load(open('work/_atoms_2156.json',encoding='utf-8'))
S=set(a)
urls=[t for t in a if t.startswith('http')]
print(len(urls))
for u in urls: print('  ',u)
print('--- appid-like')
print([t for t in a if t.startswith('8001793')])
