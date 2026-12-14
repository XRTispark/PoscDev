# -*- coding: utf-8 -*-
import json
a=json.load(open('work/_atoms_2156.json',encoding='utf-8'))
S=set(a)
for k in ['bridge','libjsapi_bridge','falcon.jsapi','savePath','downloadFile','base64:','data:image','file://']:
    print('%-18s %s'%(k, k in S))
print('--- dirs')
dirs=[t for t in a if t.startswith('/userdisk') or t in ('Pictures','Picture','picture','DCIM','Camera','Photo','Photos','Screenshots','Shots','Favorite','favorite','inbox','cache','none')]
for d in a:
    if d.startswith('/userdisk') or (d.isalpha() and d[0].isupper() and d in ('Pictures','Picture','DCIM','Camera','Photo','Photos','Screenshots','Shots','Favorite')):
        print('  ',repr(d))
