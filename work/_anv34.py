# -*- coding: utf-8 -*-
import zipfile,re
p=r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr'
z=zipfile.ZipFile(p)
d=z.read('libs/libjsapi_penguard.so')
for pat in [b'fs\x00', b'global\x00', b'penguard\x00', b'jsapi\x00']:
    offs=[m.start() for m in re.finditer(re.escape(pat),d)]
    print(pat, len(offs), [hex(x) for x in offs[:10]])
# show context of each 'penguard\0'
for m in re.finditer(b'penguard\x00',d):
    o=m.start(); print("penguard@%06x ctx=%r"%(o, d[max(0,o-40):o+20]))
