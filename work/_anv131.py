# -*- coding: utf-8 -*-
import json
a=json.load(open('work/_atoms_2156.json',encoding='utf-8'))
for lo,hi in [(1160,1260),(1320,1420)]:
    print('=== %d-%d'%(lo,hi))
    for i in range(lo,hi):
        s=a[i].replace('\n','\\n')
        print('%5d %s'%(i,s[:150]))
