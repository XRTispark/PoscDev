# -*- coding: utf-8 -*-
import zipfile,glob,os
def leb(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1; v|=(b&0x7f)<<s
        if not (b&0x80): return v,i
        s+=7
def count(d):
    c,pos=leb(d,1)
    for _ in range(c):
        v,pos=leb(d,pos); w,n=v&1,v>>1
        pos += n*2 if w else n
    return c
for p in [r'releases\cvi\pstore-glibc-S.amr',r'releases\cvi\pstore-glibc-S-1.1.0.amr',r'releases\x7p\pstore-rk-1.15.amr']:
    z=zipfile.ZipFile(p); tot=0;n=0;bad=0
    for name in z.namelist():
        if not name.endswith('.js.bin'): continue
        d=z.read(name)
        if not d or d[0]!=1: continue
        try: tot+=count(d); n+=1
        except Exception: bad+=1
    print("%-45s modules=%d atoms=%d bad=%d" % (os.path.basename(p),n,tot,bad))
