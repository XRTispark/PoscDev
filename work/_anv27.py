# -*- coding: utf-8 -*-
import zipfile,re,struct
p=r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr'
z=zipfile.ZipFile(p)
d=z.read('libs/libjsapi_penguard.so')
# all ascii strings >=3 in order, print rodata region
strs=[]
for m in re.finditer(rb'[ -~]{3,}',d):
    strs.append((m.start(),m.group().decode()))
print("total strings",len(strs))
for off,s in strs:
    print("%06x %s"%(off,s))
