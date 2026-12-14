# -*- coding: utf-8 -*-
import zipfile,json,glob,os,collections
files=sorted(glob.glob(r'pstoredownload\*.amr'))
cnt=collections.Counter(); n=0; noprops=0
rows=[]
for p in files:
    try:
        z=zipfile.ZipFile(p); m=json.loads(z.read('manifest.json').decode('utf-8'))
    except Exception as e:
        continue
    ad=(m.get('props') or {}).get('addDesktop')
    if isinstance(ad,dict):
        n+=1
        for k in ad: cnt[k]+=1
        s6=[k for k in ad if 's6' in k or 'plum' in k]
        if s6: rows.append((os.path.basename(p),s6))
    else:
        noprops+=1
print("scanned=%d has addDesktop=%d no-props=%d"%(len(files),n,noprops))
print("keys with s6/plum:",[(k,v) for k,v in cnt.items() if 's6' in k or 'plum' in k])
print("total distinct keys=%d"%len(cnt))
for r in rows[:25]: print(r)
print()
print("most common:",cnt.most_common(8))
