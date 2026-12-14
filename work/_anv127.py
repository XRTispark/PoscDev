# -*- coding: utf-8 -*-
import json
a=json.load(open('work/_atoms_2156.json',encoding='utf-8'))
for i in range(300,400):
    s=a[i].replace('\n','\\n')
    print('%5d %s'%(i,s[:150]))
