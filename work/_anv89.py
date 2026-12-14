# -*- coding: utf-8 -*-
import io
A=[l.split('\t',1)[1] for l in io.open(r'work\_rp2156_atoms_correct.txt',encoding='utf-8').read().splitlines()]
def ctx(kw,before=6,after=14):
    for i,a in enumerate(A):
        if kw in a:
            print("\n### %s @ %d"%(kw,i))
            for j in range(max(0,i-before),min(len(A),i+after)):
                print("   %4d %s"%(j,A[j].replace("\n","\\n")[:110]))
            return
for k in ['[RP] cp ','[RP] save root ','/userdisk/Favorite','file://','RIFF','[RP] dl path unverified']:
    ctx(k)
