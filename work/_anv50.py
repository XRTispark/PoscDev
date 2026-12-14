# -*- coding: utf-8 -*-
import zipfile,json,io,hashlib,struct
p=r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr'
raw=open(p,'rb').read()
z=zipfile.ZipFile(p)
m=json.loads(z.read('manifest.json').decode('utf-8'))
o=io.open(r'work\_rp2156_manifest_pretty.json','w',encoding='utf-8',newline='\n')
json.dump(m,o,ensure_ascii=False,indent=2); o.close()
# atom dump heads
A=[l.split('|',1)[1] if '|' in l else '' for l in io.open(r'work\atoms_rp2156.txt',encoding='utf-8').read().splitlines()]
seg=lambda a,b: [x for x in A[a:b]]
print("len", len(A))
for name,a,b in [("0-40",0,40),("128-134 src table",128,134),("134-300 sources",134,300)]:
    pass
print("atoms 130..160:", " | ".join(seg(130,160))[:600])
print("atoms 260..300:", " | ".join(seg(260,300))[:600])
