# -*- coding: utf-8 -*-
import json,re
a=json.load(open('work/_atoms_2156.json',encoding='utf-8'))
pats=['自定义','接口','添加','删除','源','json','JSON','parse','src=','<img','.jpg','http','正则','匹配','链接','地址']
hit=set()
for i,t in enumerate(a):
    for p in pats:
        if p in t: hit.add(i); break
print('hits',len(hit))
for i in sorted(hit):
    s=a[i].replace('\n','\\n')
    print('%5d %s'%(i,s[:170]))
