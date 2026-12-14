# -*- coding: utf-8 -*-
import json
a=json.load(open('work/_atoms_2156.json',encoding='utf-8'))
for kw in ['eval','EVAL','Function','readFile','import','loadModule','penguard','fs','writeFile','exec','shell','cp','md5Hex','getGlobal','global']:
    idx=[(i,a[i]) for i,t in enumerate(a) if t==kw]
    if idx: print('%-12s %s'%(kw,idx))
print('--- any atom containing "guard" or "Eval" or "eval"')
for i,t in enumerate(a):
    if 'guard' in t.lower() or 'eval' in t.lower(): print(i,repr(t))
