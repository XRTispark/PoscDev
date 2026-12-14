# -*- coding: utf-8 -*-
import zipfile,io
def leb(b,i):
    v=0;sh=0
    while True:
        c=b[i];i+=1
        v|=((c>>1)&0x7f)<<sh; sh+=7
        if not (c&0x80): return v,i
def parse(d):
    i=1; n,i=leb(d,i); at=[]
    for _ in range(n):
        L,i=leb(d,i)
        at.append(d[i:i+L]); i+=L
    return n,at,i
d=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr').read('app.js.bin')
n,at,end=parse(d)
print("count",n,"end",end,"expected 23079?",end==23079)
print("first5",[x.decode('utf-8','replace') for x in at[:5]])
print("last5",[x.decode('utf-8','replace') for x in at[-5:]])
# compare with atoms_rp2156.txt
lines=io.open(r'work\atoms_rp2156.txt',encoding='utf-8').read().splitlines()
print("file lines",len(lines),"match",len(lines)==len(at))
ok=sum(1 for k,l in zip(lines,at) if l.split('|',1)[1]==k.decode('utf-8','replace'))
print("exact matched lines",ok,"/",len(at))
