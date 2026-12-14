# -*- coding: utf-8 -*-
import sys, zipfile
sys.path.insert(0, r'tools\analyze')
import qjs_atoms_v2 as q

z=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr')
d=z.read('app.js.bin')
print('len',len(d),'ver',d[0])
# v2 leb on count
print('v2 leb(1) ->', q.leb(d,1))
# standard leb
def sleb(d,i):
    v=0;s=0
    while True:
        b=d[i]; i+=1
        v |= (b&0x7f)<<s
        if not (b&0x80): return v,i
        s+=7
print('std leb(1) ->', sleb(d,1))
atoms,end,status,cnt=q.parse(d)
print('v2 parse:',status,'cnt',cnt,'got',len(atoms),'end',end,'close',len(d)-end)
