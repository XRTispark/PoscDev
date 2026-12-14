# -*- coding: utf-8 -*-
import zipfile,re,io
raw=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr').read('app.js.bin')
print("size",len(raw))
# printable ascii runs
runs=[]
for m in re.finditer(rb'[\x20-\x7e]{4,}',raw):
    runs.append((m.start(),m.group().decode('ascii')))
print("ascii runs >=4:",len(runs))
# utf8 CJK runs
cjk=[]
for m in re.finditer(rb'(?:[\xe4-\xe9][\x80-\xbf]{2}|[\x20-\x7e]){2,}',raw):
    s=m.group()
    try: t=s.decode('utf-8')
    except: continue
    if re.search(r'[\u4e00-\u9fff]',t): cjk.append((m.start(),t))
print("utf8 runs with CJK:",len(cjk))
out=io.open(r'work\_rp2156_strings.txt','w',encoding='utf-8',newline='\n')
for off,s in runs: out.write("%06d\t%s\n"%(off,s))
out.write("\n===== CJK =====\n")
for off,s in cjk: out.write("%06d\t%s\n"%(off,s))
out.close()
# key probe
def probe(kw):
    hits=[(o,s) for o,s in runs if kw in s]+[(o,s) for o,s in cjk if kw in s]
    print("\n-- %s : %d"%(kw,len(hits)))
    for o,s in hits[:12]: print("   %6d %s"%(o,s[:150]))
for kw in ['/userdisk/Pictures','penguard','makeDirs','copyFile','md5Hex','1.4.4','2.15.6','file://','base64','data:image']:
    probe(kw)
