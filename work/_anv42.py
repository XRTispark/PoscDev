# -*- coding: utf-8 -*-
import zipfile,io,json
def leb(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1;v|=(b&0x7f)<<s
        if not(b&0x80):return v,i
        s+=7
def atoms_of(z,name):
    d=z.read(name)
    cnt,pos=leb(d,1); out=[]
    for _ in range(cnt):
        v,pos=leb(d,pos); w,n=v&1,v>>1
        need=n*2 if w else n
        out.append(d[pos:pos+need].decode('utf-16-le' if w else 'latin-1')); pos+=need
    return out,d[0],pos
z1=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr')
a1,v1,e1=atoms_of(z1,'app.js.bin')
print("OFFICIAL 2.15.6: atoms=%d ver=%d table_end=%d size=%d"%(len(a1),v1,e1,len(z1.read('app.js.bin'))))
z2=zipfile.ZipFile(r'projects\randompic\randompic.1.0.0.amr')
print("OUR zip entries:",z2.namelist()[:6])
a2,v2,e2=atoms_of(z2,'app.js.bin')
a3,v3,e3=atoms_of(z2,'index.js.bin')
print("OUR app.js.bin atoms=%d ver=%d size=%d"%(len(a2),v2,len(z2.read('app.js.bin'))))
print("OUR index.js.bin atoms=%d ver=%d size=%d"%(len(a3),v3,len(z2.read('index.js.bin'))))
ours=a2+a3
feat={
 'penguard':'penguard','fs module':'fs','global module':'Global','downloadFile':'downloadFile',
 'savePath':'savePath','copyFile':'copyFile','md5Hex':'md5Hex','listDir':'listDir',
 'fullscreen zoom':'translate(','touchstart':'touchstart','search(bing async)':'cn.bing.com/images/async',
 'safebooru':'safebooru','nekos':'nekos.life','pixiv yuki':'pixiv.yuki.sh','bing daily':'HPImageArchive',
 'batch save':'批量保存','update check':'/api/updates/','log upload':'/api/logs','diagnostics':'本机自检',
 'viewport':'__rpViewPort','GIF':'GIF','gallery dir candidate Favorite':'/userdisk/Favorite',
 'custom endpoint':'自定义接口','360 search':'image.so.com'
}
print("\n%-32s %-8s %-8s"%("feature","official","ours"))
for k,tok in feat.items():
    o=any(tok in a for a in a1); u=any(tok in a for a in ours)
    print("%-32s %-8s %-8s"%(k,'YES' if o else '-','YES' if u else '-'))
io.open(r'work\atoms_ours.txt','w',encoding='utf-8',newline='\n').write("\n".join(ours))
