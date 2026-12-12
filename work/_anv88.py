# -*- coding: utf-8 -*-
import zipfile,io,re,json,hashlib
def leb(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1; v|=(b&0x7f)<<s
        if not (b&0x80): return v,i
        s+=7
def parse(path):
    z=zipfile.ZipFile(path); d=z.read('app.js.bin')
    ver=d[0]; cnt,pos=leb(d,1); atoms=[]
    for _ in range(cnt):
        v,pos=leb(d,pos); w,n=v&1,v>>1
        need=n*2 if w else n
        atoms.append(d[pos:pos+need].decode('utf-16-le' if w else 'latin-1')); pos+=need
    return d,atoms,pos
for p,lab in [(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr','2.15.6'),
              (r'C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr','1.4.4'),
              (r'projects\randompic\randompic.1.0.0.amr','ours')]:
    z=zipfile.ZipFile(p)
    names=[n for n in z.namelist() if n.endswith('.js.bin')]
    if not names: print(lab,"no js.bin"); continue
    d,atoms,end=parse(p)
    cjk=[a for a in atoms if re.search(r'[\u4e00-\u9fff]',a)]
    print("%-8s jsbin=%d atoms=%d table_end=%d body=%d tag=%s cjk_atoms=%d"%(lab,len(d),len(atoms),end,len(d)-end,hex(d[0]),len(cjk)))
    if lab=='2.15.6':
        io.open(r'work\_rp2156_atoms_correct.txt','w',encoding='utf-8',newline='\n').write("\n".join("%4d\t%s"%(i,a) for i,a in enumerate(atoms)))
