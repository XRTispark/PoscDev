# -*- coding: utf-8 -*-
import zipfile,re
z=zipfile.ZipFile(r'C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr')
raw=z.read('app.js.bin')
for kw in ['bridge','libjsapi_bridge','jsapi','penguard','Global','downloadFile','savePath']:
    print("%-18s %d"%(kw,len(re.findall(re.escape(kw.encode()),raw))))
print("so:",[n for n in z.namelist() if n.endswith('.so')])
d=z.read('libs/libjsapi_bridge.so')
print("bridge so size",len(d))
s=[x.decode('latin-1') for x in re.findall(rb'[\x20-\x7e]{5,}',d)]
print("sample api names:",[x for x in s if x in ('fs','http','storage','global','downloadFile','image')][:10])
