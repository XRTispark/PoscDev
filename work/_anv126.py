# -*- coding: utf-8 -*-
import json
a=json.load(open('work/_atoms_2156.json',encoding='utf-8'))
for kw in ['data','array','length','isArray','stringify','response','body','text','content','urls','json']:
    idx=[i for i,t in enumerate(a) if t==kw]
    print('%-12s exact=%s'%(kw,idx))
print('--- contains lolicon-ish?')
print([t for t in a if 'loli' in t.lower()])
