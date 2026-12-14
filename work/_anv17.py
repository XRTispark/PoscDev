# -*- coding: utf-8 -*-
import zipfile,hashlib,json,io
p=r'C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr'
z=zipfile.ZipFile(p); m=json.loads(z.read('manifest.json').decode('utf-8'))
print("manifest keys:",list(m.keys()))
print("props present:", 'props' in m)
for name,rec in m['cert'].items():
    d=z.read(name)
    print("%-24s cert_size=%-9d real=%-9d size_ok=%s md5_ok=%s" % (
        name, rec['size'], len(d), rec['size']==len(d), hashlib.md5(d).hexdigest()==rec['md5']))
print()
# app.js.bin atoms still referencing fs APIs?
def leb(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1; v|=(b&0x7f)<<s
        if not (b&0x80): return v,i
        s+=7
def parse(d):
    cnt,pos=leb(d,1); o=[]
    for _ in range(cnt):
        v,pos=leb(d,pos); w,n=v&1,v>>1
        need=n*2 if w else n
        o.append(d[pos:pos+need].decode('utf-16-le' if w else 'latin-1')); pos+=need
    return cnt,o,pos
cnt,atoms,end=parse(z.read('app.js.bin'))
import re
for k in ['fs','fileExists','readdir','mkdir','writeFile','readFile','unlink','stat','ok']:
    idx=[i for i,a in enumerate(atoms) if a==k]
    print("exact %-12s count=%d idx=%s" % (k,len(idx),idx[:6]))
