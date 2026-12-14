# -*- coding: utf-8 -*-
import io,re
lines=io.open(r'work\atoms_rp2156.txt',encoding='utf-8').read().splitlines()
atoms=[l.split('|',1)[1] if '|' in l else '' for l in lines]
res=[]
res.append("=== exact module-name atoms ===")
for k in ['fs','global','http','storage','penguard','require','default','device','shell','os','sys']:
    idx=[i for i,a in enumerate(atoms) if a==k]
    res.append("%-12s count=%d idx=%s" % (k,len(idx),idx[:8]))
res.append("")
res.append("=== [1600..1700] ===")
for i in range(1600,1700): res.append("%4d|%s"%(i,atoms[i].replace("\n","\\n")))
io.open(r'work\_rp2156_dump3.txt','w',encoding='utf-8',newline='\n').write("\n".join(res))
print("ok")
