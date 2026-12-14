# -*- coding: utf-8 -*-
import io
lines=io.open(r'work\atoms_rp2156.txt',encoding='utf-8').read().splitlines()
atoms=[l.split('|',1)[1] if '|' in l else '' for l in lines]
o=io.open(r'work\_rp2156_dump.txt','w',encoding='utf-8',newline='\n')
for a,b in [(920,1020),(1280,1345)]:
    o.write("=== [%d..%d] ===\n"%(a,b))
    for i in range(a,min(b,len(atoms))): o.write("%4d|%s\n"%(i,atoms[i]))
o.close()
print("ok")
