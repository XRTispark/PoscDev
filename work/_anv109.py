# -*- coding: utf-8 -*-
import json
a=json.load(open('work/_atoms_2156.json',encoding='utf-8'))
print('total',len(a))
print('--- 320..330')
for i in range(318,332): print(i,repr(a[i])[:100])
print('--- 988..1030')
for i in range(988,1032): print(i,repr(a[i])[:90])
