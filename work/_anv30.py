# -*- coding: utf-8 -*-
import zipfile,struct,re
p=r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr'
z=zipfile.ZipFile(p)
d=z.read('libs/libjsapi_penguard.so')
# scan short strings in rodata window
lo,hi=0x3a80,0x3c30
print("raw rodata window:")
seg=d[lo:hi]
i=0
while i<len(seg):
    if 32<=seg[i]<127:
        j=i
        while j<len(seg) and 32<=seg[j]<127: j+=1
        print("  %06x %r"%(lo+i,seg[i:j].decode()))
        i=j
    else:
        i+=1
