# -*- coding: utf-8 -*-
import zipfile,os,io,re
p=r'releases\cvi\pstore-glibc-S.amr'
z=zipfile.ZipFile(p)
names=z.namelist()
tot=sum(i.file_size for i in z.infolist())
print("entries",len(names),"uncompressed",tot, "MB=%.2f"%(tot/1048576))
js=[n for n in names if n.endswith('.js.bin')]
print("js.bin",len(js))
man=z.read('manifest.json') if 'manifest.json' in names else b''
print(man[:300].decode('utf-8','replace'))
