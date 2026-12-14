# -*- coding: utf-8 -*-
import zipfile,re,json,io,glob,os
p=r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr'
z=zipfile.ZipFile(p)
raw=z.read('app.js.bin')
for kw in ['bridge','libjsapi_bridge','falcon.jsapi','jsapi.']:
    print("%-18s %d"%(kw,len(re.findall(re.escape(kw.encode()),raw))))
print("so list:",[n for n in z.namelist() if n.endswith('.so')][:3],"...")
print("any bridge so:",[n for n in z.namelist() if 'bridge' in n])
# png info
png=z.read('app_icon.png')
print("png sig",png[:8],"size field",int.from_bytes(png[16:20],'big'),int.from_bytes(png[20:24],'big'))
# pstoredownload manifest entry
mf=r'pstoredownload\manifest.json'
if os.path.exists(mf):
    d=json.load(io.open(mf,encoding='utf-8'))
    print("manifest type",type(d).__name__, list(d)[:5] if isinstance(d,dict) else len(d))
