# -*- coding: utf-8 -*-
import json
a=json.load(open('work/_atoms_2156.json',encoding='utf-8'))
for i in range(128,300):
    s=a[i].replace('\n','\\n')
    print('%5d %r'%(i,a[i]) if len(a[i])<100 else '%5d %s'%(i,s[:150]))
