# -*- coding: utf-8 -*-
import zipfile
z=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr')
tot=0; libs=0
for i in z.infolist():
    tot+=i.compress_size
    if i.filename.startswith('libs/'): libs+=i.compress_size
print("sum compressed",tot,"file",1345155)
print("libs compressed",libs,"=%.1f%%"%(100.0*libs/1345155))
for n in ['app.js.bin','app_icon.png','manifest.json']:
    i=z.getinfo(n); print("  %-14s stored=%d compressed=%d"%(n,i.file_size,i.compress_size))
print("if only 2 so copies: total approx %.0f B"%(1345155 - libs + 13420 + 15513))
