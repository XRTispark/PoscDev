# -*- coding: utf-8 -*-
import zipfile
z=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr')
d=z.read('app.js.bin')
def std(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1;v|=(b&0x7f)<<s
        if not b&0x80: return v,i
        s+=7
def var(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1;v|=((b>>1)&0x7f)<<s
        if not b&0x80: return v,i
        s+=7
cnt,pos=std(d,1)
print('count',cnt)
atoms=[];i=pos
for k in range(cnt):
    n,j=var(d,i)
    w=n&1; ln=n>>1
    nb=ln*2 if w else ln
    raw=d[j:j+nb]
    atoms.append(raw.decode('utf-16-le' if w else 'latin-1'))
    i=j+nb
print('end',i,'wide count',sum(1 for a in atoms if any(ord(c)>127 for c in a)))
print('tail at end:', d[i:i+24].hex(' '))
print('bytes at 11703:', d[11703:11703+24].hex(' '), repr(d[11703:11703+24]))
print('file len', len(d), 'body', len(d)-i)
print('CJK atoms', sum(1 for a in atoms if any('\u4e00'<=c<='\u9fff' for c in a)))
print('first 6', atoms[:6])
print('last 6', atoms[-6:])
