# -*- coding: utf-8 -*-
import zipfile,json,glob,os,collections
files=glob.glob(r'releases\**\*.amr',recursive=True)+glob.glob(r'work\**\*.amr',recursive=True)
cnt=collections.Counter(); n=0
hits=[]
for p in files:
    try:
        z=zipfile.ZipFile(p); m=json.loads(z.read('manifest.json').decode('utf-8'))
    except Exception: continue
    ad=(m.get('props') or {}).get('addDesktop')
    if isinstance(ad,dict):
        n+=1
        for k in ad: cnt[k]+=1
        ks=[k for k in ad if 's6' in k]
        if ks: hits.append((os.path.basename(p),ks))
print("packages with props.addDesktop:",n)
print("keys containing s6:", [ (k,v) for k,v in cnt.items() if 's6' in k])
for h in hits[:15]: print(h)
print()
print("top keys:",cnt.most_common(40))
