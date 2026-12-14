# -*- coding: utf-8 -*-
import zipfile
d=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr').read('app.js.bin')
def leb(b,i,shift_variant):
    v=0;sh=0
    while True:
        c=b[i];i+=1
        if shift_variant=='half': v|=((c>>1)&0x7f)<<sh
        else: v|=(c&0x7f)<<sh
        sh+=7
        if not (c&0x80): return v,i
def parse(count_mode):
    i=1
    cnt,i=leb(d,i,count_mode)
    at=[]
    for _ in range(cnt):
        L,i=leb(d,i,'half')
        if L<0 or i+L>len(d): return cnt,at,i,'overrun'
        at.append(d[i:i+L]); i+=L
    return cnt,at,i,'ok'
for mode in ['half','std']:
    try:
        cnt,at,end,st=parse(mode)
        print("mode",mode,"count",cnt,"end",end,"state",st,"last3",[x.decode('utf-8','replace')[:40] for x in at[-3:]])
        good=sum(1 for x in at if all(32<=c<127 or c>=0x80 for c in x))
        print("   printable-ish",good,"/",len(at))
    except Exception as e:
        print("mode",mode,"ERR",e)
