# -*- coding: utf-8 -*-
import zipfile,json,io
p=r'C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr'
z=zipfile.ZipFile(p)
open(r'work\_rp144_x\app.js.bin','wb').write(z.read('app.js.bin'))
d=json.load(io.open(r'work\_rp2156_atoms_v2.json',encoding='utf-8'))
k=list(d)[0]; v=d[k]
print("jsonv type",type(v).__name__)
if isinstance(v,dict): print("subkeys",list(v)); 
if isinstance(v,dict) and 'atoms' in v:
    at=v['atoms']; print("atoms",len(at),type(at[0]),at[:5])
