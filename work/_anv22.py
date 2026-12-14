# -*- coding: utf-8 -*-
import io,re
lines=io.open(r'work\atoms_rp2156.txt',encoding='utf-8').read().splitlines()
atoms=[l.split('|',1)[1] if '|' in l else '' for l in lines]
zh=[(i,a) for i,a in enumerate(atoms) if re.search(r'[\u4e00-\u9fff]',a) and len(a)>1]
print("chinese atoms:",len(zh))
o=io.open(r'work\_rp2156_zh.txt','w',encoding='utf-8',newline='\n')
for i,a in zh: o.write("%4d|%s\n"%(i,a))
o.close()
print("written")
