# -*- coding: utf-8 -*-
import json,io
a=json.load(io.open(r'work\_rp144_atoms_v2.json',encoding='utf-8'))
b=json.load(io.open(r'work\_rp2156_atoms_v2.json',encoding='utf-8'))
print("144 json keys",list(a))
ka=list(a)[0]; kb=list(b)[0]
va=a[ka]; vb=b[kb]
print(type(va), list(va)[:5] if isinstance(va,dict) else len(va))
