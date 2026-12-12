# -*- coding: utf-8 -*-
import zipfile,json,hashlib,io,os
p=r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr'
z=zipfile.ZipFile(p)
print("== entries ==")
for i in z.infolist():
    print("%-34s comp=%-9d raw=%-9d %s sys=%d attr=%08x" % (i.filename,i.compress_size,i.file_size,i.date_time,i.create_system,i.external_attr))
m=json.loads(z.read('manifest.json').decode('utf-8'))
print("\n== manifest ==", len(json.dumps(m)))
print(json.dumps(m,ensure_ascii=False,indent=1)[:1800])
# utf-16 or ascii strings scan on app.js.bin
d=z.read('app.js.bin')
print("\napp.js.bin",len(d),"first bytes",d[:16].hex())
