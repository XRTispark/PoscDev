# -*- coding: utf-8 -*-
import io,json
d=json.load(io.open(r'work\harmony_8001793430496591\atoms_v2.json',encoding='utf-8'))
out=io.open(r'work\_anv_atoms_dump.txt','w',encoding='utf-8',newline='\n')
for i,t in enumerate(d):
    out.write("%4d|%s\n"%(i,t.replace("\n","\\n")))
out.close()
print("ok",len(d))
