# -*- coding: utf-8 -*-
import zipfile,json,hashlib,struct,io,os
p=r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr'
raw=open(p,'rb').read()
z=zipfile.ZipFile(p)
names=z.namelist()
m=json.loads(z.read('manifest.json').decode('utf-8'))
print("size",len(raw),"md5",hashlib.md5(raw).hexdigest().upper())
print("entries",len(names),"libs",len([n for n in names if n.startswith('libs/')]),"cert",len(m['cert']))
ok=bad=0
for c in m['cert']:
    d=z.read(c['name']); 
    if len(d)==c['size'] and hashlib.md5(d).hexdigest()==c['md5']: ok+=1
    else: bad+=1
print("cert ok",ok,"bad",bad, "cert_keys", sorted(m['cert'][0].keys()))
print("manifest keys",list(m.keys()))
d=z.read('app.js.bin')
print("app.js.bin",len(d),"tag",hex(d[0]),"ver",d[1])
# atom table
i=2; n=0
while i<len(d) and d[i]!=0:
    n+=1
    while d[i]!=0: i+=1
    i+=1
print("atoms scanned",n,"table end",i)
print("libs top:",[n for n in names if n.count('/')==1][:5],"count",len([n for n in names if n.count('/')==1]))
print("platform dirs",len([n for n in names if n.count('/')==2 and n.split('/')[2]=='libjsapi_penguard.so']))
imgs=[n for n in names if n.endswith('.png')]
print("png",imgs)
