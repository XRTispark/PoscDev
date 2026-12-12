# -*- coding: utf-8 -*-
import io,re
lines=io.open(r'work\_rp2156_atoms_correct.txt',encoding='utf-8').read().splitlines()
A=[]
for l in lines:
    p=l.split('\t',1)
    A.append(p[1] if len(p)>1 else '')
print("A",len(A))
def ctx(kw,before=6,after=14):
    for i,a in enumerate(A):
        if kw in a:
            print("\n### %s @ %d"%(kw,i))
            for j in range(max(0,i-before),min(len(A),i+after)):
                print("   %4d %s"%(j,A[j].replace("\n","\\n")[:110]))
            return
    print("\n### %s NOT FOUND"%kw)
for k in ['[RP] cp ','save root','/userdisk/Favorite','file://','RIFF','dl path unverified']:
    ctx(k)
