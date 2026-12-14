# -*- coding: utf-8 -*-
import json
a=json.load(open('work/_atoms_2156.json',encoding='utf-8'))
for i in range(1420,1530):
    s=a[i].replace('\n','\\n')
    print('%5d %s'%(i,s[:160]))
