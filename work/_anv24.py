# -*- coding: utf-8 -*-
import io
lines=io.open(r'work\atoms_rp2156.txt',encoding='utf-8').read().splitlines()
atoms=[l.split('|',1)[1] if '|' in l else '' for l in lines]
res=[]
for a,b in [(920,1020),(1280,1345)]:
    res.append("=== [%d..%d] ==="%(a,b))
    for i in range(a,min(b,len(atoms))):
        res.append("%4d|%s"%(i,atoms[i].replace("\\n","\\\\n")))
io.open(r'work\_rp2156_dump2.txt','w',encoding='utf-8',newline='\n').write("\n".join(res))
print("ok")
