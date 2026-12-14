# -*- coding: utf-8 -*-
import zipfile,json,hashlib,sys
sys.path.insert(0,r'tools\analyze')
import qjs_atoms_v2 as q
p=r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr'
b=open(p,'rb').read()
z=zipfile.ZipFile(p)
m=json.loads(z.read('manifest.json').decode('utf-8'))
print('bytes',len(b),'md5',hashlib.md5(b).hexdigest().upper())
print('entries',len(z.namelist()),'cert',len(m['cert']))
ok=bad=0
for n,v in m['cert'].items():
    d=z.read(n)
    if len(d)==v['size'] and hashlib.md5(d).hexdigest()==v['md5']: ok+=1
    else: bad+=1
print('cert ok',ok,'bad',bad)
print('appid',m['appid'],'ver',m['version'],'props',list(m['props'].keys()))
items,end,cnt=q.parse_items(z.read('app.js.bin'))
print('atoms',cnt,'end',end,'body',len(z.read('app.js.bin'))-end)
# entity dedupe
import collections
h=collections.Counter()
for n in z.namelist():
    if n.endswith('.so'): h[hashlib.md5(z.read(n)).hexdigest()]+=1
print('so entities',len(h),'total so',sum(h.values()))
