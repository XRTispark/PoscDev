# -*- coding: utf-8 -*-
import zipfile, json
def std(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1;v|=(b&0x7f)<<s
        if not b&0x80: return v,i
        s+=7
def parse(d):
    assert d[0]==1
    cnt,pos=std(d,1)
    atoms=[];i=pos;wide_n=0
    for k in range(cnt):
        n,j=std(d,i)
        w=n&1; ln=n>>1; nb=ln*2 if w else ln
        raw=d[j:j+nb]
        if w:
            wide_n+=1
            try: t=raw.decode('utf-16-le')
            except: t=raw.decode('utf-16-le','replace')
        else:
            t=raw.decode('latin-1')
        atoms.append(t); i=j+nb
    return atoms,i,wide_n

for p,lab in [(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr','2156'),
              (r'C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr','144')]:
    d=zipfile.ZipFile(p).read('app.js.bin')
    atoms,end,wn=parse(d)
    cjk=sum(1 for a in atoms if any('\u4e00'<=c<='\u9fff' for c in a))
    ident=sum(1 for a in atoms if a.isidentifier())
    print(lab,'atoms',len(atoms),'wide',wn,'end',end,'body',len(d)-end,'cjk',cjk,'ident',ident)
    print('   sample',atoms[:8])
    print('   sample-mid',atoms[len(atoms)//2:len(atoms)//2+6])
    json.dump(atoms,open('work/_atoms_%s.json'%lab,'w',encoding='utf-8'),ensure_ascii=False,indent=0)
