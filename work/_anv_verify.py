# -*- coding: utf-8 -*-
import zipfile
def leb_std(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1; v|=(b&0x7f)<<s
        if not (b&0x80): return v,i
        s+=7
def parse(d):
    cnt,pos=leb_std(d,1); items=[]
    for _ in range(cnt):
        v,pos=leb_std(d,pos); w,n=v&1,v>>1
        need=n*2 if w else n
        raw=d[pos:pos+need]
        items.append(raw.decode('utf-16-le' if w else 'latin-1')); pos+=need
    return cnt,items,pos,len(d)
p=r"work\pkg_144_clean\app.js.bin"
d=open(p,'rb').read()
c,it,end,sz=parse(d)
print("target app.js.bin size",sz,"count",c,"table end 0x%x"%end,"trailing",sz-end)
print("first 6:",it[:6])
print("atom109:",it[109])
print("rt179 check")
