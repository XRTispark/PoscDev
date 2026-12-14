# -*- coding: utf-8 -*-
import zipfile
z=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr')
d=z.read('app.js.bin')
def std(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1;v|=(b&0x7f)<<s
        if not b&0x80: return v,i
        s+=7
def read_leb(d,i,mode):
    v=0;s=0
    while True:
        b=d[i];i+=1
        v |= ((b&0x7f) if mode=='std' else ((b>>1)&0x7f))<<s
        if not b&0x80: return v,i
        s+=7
cnt,pos=std(d,1)
for mode in ('std','var'):
    i=pos;ok=True;first=None
    for k in range(cnt):
        try:
            n,j=read_leb(d,i,mode)
        except IndexError:
            ok=False;print(mode,'OVERFLOW at atom',k);break
        w=n&1; ln=n>>1; nb=ln*2 if w else ln
        if j+nb>len(d): ok=False;print(mode,'OOB at atom',k,'n',n);break
        i=j+nb
    if ok: print(mode,'end',i,'body',len(d)-i,'tail',d[i:i+16].hex(' '))
