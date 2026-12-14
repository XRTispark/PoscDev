# -*- coding: utf-8 -*-
import zipfile,re,io
raw=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr').read('app.js.bin')
# UTF-16LE CJK runs
cjk=[]
for m in re.finditer(rb'(?:[\x00-\xff][\x4e-\x9f]){2,}',raw):
    b=m.group()
    try: t=b.decode('utf-16-le')
    except: continue
    if re.search(r'[\u4e00-\u9fff]',t): cjk.append((m.start(),t))
print("utf16 cjk runs:",len(cjk))
seen=[]
for o,t in cjk:
    t=t.strip('\x00')
    if len(t)>=2 and t not in seen: seen.append(t)
print(len(seen))
for i in range(0,min(len(seen),200),5):
    print("  "+" ▸ ".join(seen[i:i+5])[:230])
