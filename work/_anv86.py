# -*- coding: utf-8 -*-
import zipfile,io
def leb_h(b,i):
    v=0;sh=0
    while True:
        c=b[i];i+=1; v|=((c>>1)&0x7f)<<sh; sh+=7
        if not (c&0x80): return v,i
def leb_std(b,i):
    v=0;sh=0
    while True:
        c=b[i];i+=1; v|=(c&0x7f)<<sh; sh+=7
        if not (c&0x80): return v,i
for p,label in [(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr','2.15.6'),
                (r'C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr','1.4.4')]:
    d=zipfile.ZipFile(p).read('app.js.bin')
    n,i=leb_std(d,1); at=[]
    ok=True
    for _ in range(n):
        try: L,i=leb_h(d,i)
        except IndexError: ok=False;break
        if i+L>len(d): ok=False;break
        at.append(d[i:i+L].decode('utf-8','replace')); i+=L
    print(label,"file",len(d),"| count(standard LEB)",n,"| parsed",len(at),"| table_end",i,"| body",len(d)-i,"| ok",ok)
    print("   first6",at[:6],"last4",at[-4:])
    cjk=[x for x in at if any('\u4e00'<=c<='\u9fff' for c in x)]
    print("   cjk atoms",len(cjk))
    if label=='2.15.6':
        io.open(r'work\_rp2156_atoms_final.txt','w',encoding='utf-8',newline='\n').write("\n".join("%4d\t%s"%(k,x) for k,x in enumerate(at)))
