# -*- coding: utf-8 -*-
import zipfile,json,io,glob,os,re
# 1) is the 64hex / sibling appid present elsewhere?
hexs='c7b5a71c778f0ac2b1723c4b0b108137d417e81baf03abcd63089dca09229581'
hits=[]
for p in glob.glob(r'pstoredownload\*.amr'):
    try: z=zipfile.ZipFile(p)
    except Exception: continue
    for n in z.namelist():
        if not n.endswith('.bin'): continue
        try: d=z.read(n)
        except Exception: continue
        if n.endswith('.bin') and d[:1]==b'\x01':
            if b'c7b5a71c' in d or b'8001793430496590' in d:
                hits.append(os.path.basename(p))
print("packages containing token/sibling appid:",sorted(set(hits))[:10])
# 2) our manifest full props
z=zipfile.ZipFile(r'projects\randompic\randompic.1.0.0.amr')
m=json.loads(z.read('manifest.json').decode('utf-8'))
print("\nOUR manifest:",json.dumps({k:(v if k!='props' else {'addDesktop':'<%d keys>'%len(v['addDesktop']),'other':[x for x in v if x!='addDesktop']}) for k,v in m.items() if k!='cert'},ensure_ascii=False))
print("OUR zip:",z.namelist())
