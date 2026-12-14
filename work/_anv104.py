# -*- coding: utf-8 -*-
import os, sys, zipfile, glob
def std(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1;v|=(b&0x7f)<<s
        if not b&0x80: return v,i
        s+=7
def parse(d):
    if not d or d[0]!=1: return None,'ver=0x%02x'%(d[0] if d else -1)
    try: cnt,pos=std(d,1)
    except Exception as e: return None,'count:%s'%e
    i=pos; atoms=[]
    for k in range(cnt):
        try: n,j=std(d,i)
        except Exception: return None,'oob@%d'%k
        w=n&1; ln=n>>1; nb=ln*2 if w else ln
        if j+nb>len(d): return None,'oob2@%d'%k
        raw=d[j:j+nb]
        try: t=raw.decode('utf-16-le') if w else raw.decode('latin-1')
        except Exception: return None,'dec@%d'%k
        atoms.append(t); i=j+nb
    return (atoms,i),None

res={'ok':0,'fail':0}; bad=[]
files=[]
for root,dirs,fs in os.walk('.'):
    if '.git' in root or 'node_modules' in root: continue
    for f in fs:
        if f.endswith('.js.bin'): files.append(os.path.join(root,f))
print('js.bin files',len(files))
for p in files[:400]:
    d=open(p,'rb').read()
    r,err=parse(d)
    if r: res['ok']+=1
    else:
        res['fail']+=1
        if len(bad)<8: bad.append((p,err,d[:4].hex()))
print(res)
for b in bad: print('  ',b)
