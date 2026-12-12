# -*- coding: utf-8 -*-
import zipfile,json,hashlib
p=r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr'
z=zipfile.ZipFile(p); m=json.loads(z.read('manifest.json').decode('utf-8'))
c=m['cert']
print("cert type",type(c).__name__,"len",len(c))
if isinstance(c,dict):
    items=list(c.items())[:2]; print("sample kv",items)
    ok=bad=0
    for name,md5v in c.items():
        d=z.read(name)
        if hashlib.md5(d).hexdigest()==md5v: ok+=1
        else: bad+=1
    print("cert ok",ok,"bad",bad)
print("manifest keys",list(m.keys()))
d=z.read('app.js.bin')
i=2;n=0
while i<len(d) and d[i]!=0:
    n+=1
    while d[i]!=0: i+=1
    i+=1
print("app.js.bin",len(d),"atoms",n,"table_end",i)
