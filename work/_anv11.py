# -*- coding: utf-8 -*-
import zipfile,hashlib,io,json,os
p=r'C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr'
print("exists",os.path.exists(p),"size",os.path.getsize(p))
d=open(p,'rb').read()
print("md5",hashlib.md5(d).hexdigest())
z=zipfile.ZipFile(p)
for i in z.infolist():
    print("%-24s %10d -> %8d  crc=%08x dt=%s sys=%d ext=%08x" % (i.filename,i.file_size,i.compress_size,i.CRC,i.date_time,i.create_system,i.external_attr))
if 'manifest.json' in z.namelist():
    m=json.loads(z.read('manifest.json').decode('utf-8'))
    print(json.dumps(m,ensure_ascii=False,indent=2)[:1500])
