# -*- coding: utf-8 -*-
import io
A=[l.split('|',1)[1] if '|' in l else '' for l in io.open(r'work\atoms_rp2156.txt',encoding='utf-8').read().splitlines()]
o=io.open(r'work\_rp2156_pg.txt','w',encoding='utf-8',newline='\n')
for i in range(1660,1720):
    o.write("%4d %s\n"%(i,A[i]))
o.close()
print("\n".join("%4d %s"%(i,A[i]) for i in range(1660,1720)))
