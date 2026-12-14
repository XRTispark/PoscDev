# -*- coding: utf-8 -*-
import zipfile,re
def leb(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1; v|=(b&0x7f)<<s
        if not (b&0x80): return v,i
        s+=7
def parse(d):
    cnt,pos=leb(d,1); at=[]
    for _ in range(cnt):
        v,pos=leb(d,pos); w,n=v&1,v>>1
        need=n*2 if w else n
        at.append(d[pos:pos+need].decode('utf-16-le' if w else 'latin-1')); pos+=need
    return at,pos
z=zipfile.ZipFile(r'projects\randompic\randompic.1.0.0.amr')
for n in ['app.js.bin','index.js.bin']:
    d=z.read(n); at,end=parse(d)
    print(n,len(d),"atoms",len(at),"table_end",end,"body",len(d)-end)
    if n=='index.js.bin':
        print("  bridge atoms:",[a for a in at if 'bridge' in a][:5])
        print("  first 20:",at[:20])
        print("  has fs/downloadFile/savePath:",[a for a in at if a in ('fs','downloadFile','savePath','Global','jsapi')])
