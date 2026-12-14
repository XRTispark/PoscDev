# -*- coding: utf-8 -*-
import io
lines=io.open(r'work\atoms_rp2156.txt',encoding='utf-8').read().splitlines()
atoms=[l.split('|',1)[1] if '|' in l else '' for l in lines]
res=[]
def dump(a,b,t):
    res.append("=== %s [%d..%d] ==="%(t,a,b))
    for i in range(a,min(b,len(atoms))): res.append("%4d|%s"%(i,atoms[i].replace("\n","\\n")))
dump(420,560,"methods-1")
dump(560,700,"methods-2")
io.open(r'work\_rp2156_dump5.txt','w',encoding='utf-8',newline='\n').write("\n".join(res))
print("ok")
