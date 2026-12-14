# -*- coding: utf-8 -*-
import json,re
a=json.load(open('work/_atoms_2156.json',encoding='utf-8'))
# print index range around custom page candidates
for kw in ['fetchCustomPageCandidates','tryCustomCandidate','customCands','customHost','failCustom','showCustomLocal','loadCustom']:
    for i,t in enumerate(a):
        if t==kw:
            print('== %s @ %d'%(kw,i))
            for j in range(max(0,i-14), min(len(a), i+22)):
                s=a[j].replace('\n','\\n')
                if s.strip(): print('  %5d %s'%(j,s[:150]))
            break
