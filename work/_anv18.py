# -*- coding: utf-8 -*-
import zipfile,hashlib
p=r'C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr'
z=zipfile.ZipFile(p)
so=z.read('libs/libjsapi_bridge.so')
print("so size",len(so),"md5",hashlib.md5(so).hexdigest())
# find printable ascii strings >=6
import re
s=set()
for m in re.finditer(rb'[ -~]{6,}',so):
    t=m.group().decode()
    if any(k in t.lower() for k in ['falcon','bridge','jsapi','register','module','shell','files','custom_init']):
        s.add(t)
for t in sorted(s)[:60]: print(" ",t)
