# -*- coding: utf-8 -*-
import json,io,zipfile
def load(p):
    d=json.load(io.open(p,encoding='utf-8'))
    k=list(d)[0]
    return k,d[k]
k1,a=load(r'work\_rp2156_atoms_v2.json')
k2,b=load(r'work\_rp144_atoms_v2.json')
print("2156 module",k1,"atoms",len(a),"| 144 module",k2,"atoms",len(b))
print("2156 sample",a[:8])
print("144 sample",b[:8])
A=set(a); B=set(b)
print("2156 only:",len(A-B),"| 144 only:",len(B-A),"| common:",len(A&B))
import re
new=sorted(A-B)
print("\n--- new atoms in 2.15.6 (non-trivial, len>3) ---")
out=[x for x in new if len(x)>3]
print(len(out))
for i in range(0,min(len(out),240),6):
    print("  "+" | ".join(out[i:i+6])[:300])
