# -*- coding: utf-8 -*-
import json
a=json.load(open('work/_atoms_2156.json',encoding='utf-8'))
idx=[i for i,t in enumerate(a) if 'penguard' in t]
print('penguard at',idx)
print('1665..1725:')
for i in range(1660,1730): print(' ',i,repr(a[i])[:70])
