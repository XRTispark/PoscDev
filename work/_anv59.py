# -*- coding: utf-8 -*-
import json,io
d=json.load(io.open(r'work\_rp2156_atoms_v2.json',encoding='utf-8'))
print(type(d))
if isinstance(d,list):
    r=d[0]; print("keys",list(r))
    for k,v in r.items():
        if isinstance(v,list): print(k,"list len",len(v), "first3",v[:3])
        else: print(k,"=",v)
elif isinstance(d,dict):
    print(list(d))
