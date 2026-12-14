# -*- coding: utf-8 -*-
import io,re
lines=io.open(r'work\atoms_rp2156.txt',encoding='utf-8').read().splitlines()
atoms=[l.split('|',1)[1] if '|' in l else '' for l in lines]
res=[]
def dump(a,b,t):
    res.append("=== %s [%d..%d] ==="%(t,a,b))
    for i in range(a,min(b,len(atoms))): res.append("%4d|%s"%(i,atoms[i].replace("\n","\\n")))
dump(880,930,"module/importer")
dump(130,300,"sources")
dump(300,420,"settings?")
io.open(r'work\_rp2156_dump4.txt','w',encoding='utf-8',newline='\n').write("\n".join(res))
print("ok")
