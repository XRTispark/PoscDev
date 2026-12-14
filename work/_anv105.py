# -*- coding: utf-8 -*-
import os
def std(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1;v|=(b&0x7f)<<s
        if not b&0x80: return v,i
        s+=7
def enc(v):
    out=bytearray()
    while True:
        b=v&0x7f; v>>=7
        if v: out.append(b|0x80)
        else: out.append(b); return bytes(out)
def parse(d):
    cnt,pos=std(d,1); i=pos; atoms=[]
    for k in range(cnt):
        n,j=std(d,i); w=n&1; ln=n>>1; nb=ln*2 if w else ln
        atoms.append((d[j:j+nb], w)); i=j+nb
    return atoms,i
def reencode(atoms):
    out=bytearray(b'\x01'); out+=enc(len(atoms))
    for raw,w in atoms:
        out+=enc(((len(raw)//2 if w else len(raw))<<1)|w); out+=raw
    return bytes(out)

files=[]
for root,dirs,fs in os.walk('.'):
    if '.git' in root or 'node_modules' in root: continue
    for f in fs:
        if f.endswith('.js.bin'): files.append(os.path.join(root,f))
ok=bad=0; tot=0; badl=[]
for p in files:
    d=open(p,'rb').read()
    if not d or d[0]!=1: continue
    try: atoms,end=parse(d)
    except Exception: bad+=1; badl.append((p,'parse')); continue
    if reencode(atoms)==d[:end]:
        ok+=1; tot+=len(atoms)
    else:
        bad+=1; badl.append((p,'roundtrip'))
print('files',len(files),'ok',ok,'bad',bad,'atoms',tot)
for b in badl[:6]: print('  ',b)
