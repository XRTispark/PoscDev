# -*- coding: utf-8 -*-
import zipfile,json,hashlib
p=r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr'
z=zipfile.ZipFile(p); m=json.loads(z.read('manifest.json').decode('utf-8'))
c=m['cert']
for name in ['app.js.bin','libs/libjsapi_penguard.so','app_icon.png']:
    d=z.read(name)
    print(name,"actual size",len(d),"md5",hashlib.md5(d).hexdigest(),"cert",c.get(name))
ok=bad=0; badnames=[]
for name,v in c.items():
    d=z.read(name)
    if len(d)==v['size'] and hashlib.md5(d).hexdigest()==v['md5']: ok+=1
    else:
        bad+=1; badnames.append((name,len(d),v['size'],hashlib.md5(d).hexdigest()[:8],v['md5'][:8]))
print("cert ok",ok,"bad",bad)
for b in badnames[:5]: print("  ",b)
print("names in zip not in cert:",[n for n in z.namelist() if n not in c])
