# -*- coding: utf-8 -*-
import json
a=json.load(open('work/_atoms_2156.json',encoding='utf-8'))
for lo,hi in [(880,975),(1525,1580)]:
    print('=== %d-%d'%(lo,hi))
    for i in range(lo,hi):
        s=a[i].replace('\n','\\n')
        print('%5d %s'%(i,s[:150]))
