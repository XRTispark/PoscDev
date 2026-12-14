# -*- coding: utf-8 -*-
import os
def leb(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1; v|=(b&0x7f)<<s
        if not (b&0x80): return v,i
        s+=7
def lebenc(v):
    o=bytearray()
    while True:
        b=v&0x7f; v>>=7
        if v: o.append(b|0x80)
        else: o.append(b); return bytes(o)
def parse(d):
    cnt,pos=leb(d,1); items=[]
    for _ in range(cnt):
        v,pos=leb(d,pos); w,n=v&1,v>>1
        need=n*2 if w else n
        raw=d[pos:pos+need]
        items.append((raw.decode('utf-16-le' if w else 'latin-1'),w,raw))
        pos+=need
    return cnt,items,pos
def reenc(d):
    cnt,items,end=parse(d)
    o=bytearray(b'\x01'); o+=lebenc(cnt)
    for t,w,raw in items:
        o+=lebenc(len(raw)//2<<1|1) if w else lebenc(len(raw)<<1)
        o+=raw
    return bytes(o),end,cnt,items
rows=[('s1140 (penbili)',r'work\bytecode_samples\s1140.bin'),
      ('s1393',r'work\bytecode_samples\s1393.bin'),
      ('s1395',r'work\bytecode_samples\s1395.bin'),
      ('minesweeper',r'work\app_mine.bin'),
      ('rp144 (v1.4.4)',r'work\pkg_144_clean\app.js.bin'),
      ('rp179 (v1.7.9)',r'work\device_randomimage2\app.js.bin'),
      ('loli v2.1.20',r'work\device_2089\a\app.js.bin'),
      ('loli app idx',r'work\device_2089\a\index.js.bin')]
for name,p in rows:
    if not os.path.exists(p): print(name,'MISSING'); continue
    d=open(p,'rb').read()
    try:
        e,end,cnt,items=reenc(d)
        ok = (e==d[:len(e)] and len(e)==end)
        print("%-18s size=%6d count=%4d end=0x%-6x identical=%s  前3=%r" % (name,len(d),cnt,end,ok,[t for t,_,_ in items[:3]]))
    except Exception as ex:
        print("%-18s FAIL %s"%(name,ex))
