# -*- coding: utf-8 -*-
import json
a=json.load(open('work/_atoms_2156.json',encoding='utf-8'))
for kw in ['kind','html','json','text','plain','page','img','image','src','href','regex','match','test','exec','replace','split','substring','indexOf','toLowerCase','trim','encodeURIComponent','decodeURIComponent']:
    idx=[i for i,t in enumerate(a) if t==kw]
    if idx: print('%-20s %s'%(kw,idx))
