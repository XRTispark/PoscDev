# -*- coding: utf-8 -*-
import os,io,json
def leb(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1; v|=(b&0x7f)<<s
        if not (b&0x80): return v,i
        s+=7
def parse(d):
    assert d[0]==1, hex(d[0])
    cnt,pos=leb(d,1); items=[]
    for _ in range(cnt):
        v,pos=leb(d,pos); w,n=v&1,v>>1
        need=n*2 if w else n
        raw=d[pos:pos+need]
        if pos+need>len(d): raise ValueError("trunc atom %d"%len(items))
        items.append(raw.decode('utf-16-le' if w else 'latin-1')); pos+=need
    return cnt,items,pos
def lebenc(v):
    o=bytearray()
    while True:
        b=v&0x7f; v>>=7
        if v: o.append(b|0x80)
        else: o.append(b); return bytes(o)
def reenc(d):
    cnt,items,end=parse(d)
    o=bytearray(b'\x01'); o+=lebenc(cnt)
    # need raw; reparse simply to rebuild raw
    pos=len(lebenc(cnt))+1
    for t in items:
        v,pos2=leb(d,pos); w,n=v&1,v>>1
        need=n*2 if w else n
        o+=lebenc(n<<1|w)+d[pos2:pos2+need]
        pos=pos2+need
    return bytes(o),end,cnt
files={
 's1140':r'work\bytecode_samples\s1140.bin',
 's1393':r'work\bytecode_samples\s1393.bin',
 's1395':r'work\bytecode_samples\s1395.bin',
 'rp144':r'work\pkg_144_clean\app.js.bin',
}
for k,v in files.items():
    d=open(v,'rb').read()
    try:
        e,end,cnt=reenc(d)
        print("%-6s size=%6d count=%4d table_end=0x%x byte_identical=%s" % (k,len(d),cnt,end,e==d[:len(e)] and len(e)==end))
    except Exception as ex:
        print(k,"FAIL",ex)
