# -*- coding: utf-8 -*-
import zipfile,re
raw=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr').read('app.js.bin')
def show(kw,n=160):
    idx=[m.start() for m in re.finditer(re.escape(kw.encode()),raw)]
    print("\n== %s (%d) =="%(kw,len(idx)))
    for i in idx[:4]:
        seg=raw[max(0,i-70):i+n]
        print("  @%d %s"%(i,seg.decode('utf-8','replace').replace('\n','\\n')))
for k in ['translate(','scale(','transformOrigin','fsScale','触摸','双指','缩略','保存到','相册','批量']:
    show(k,120)
