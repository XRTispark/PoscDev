# -*- coding: utf-8 -*-
import json
a=json.load(open('work/_atoms_144.json',encoding='utf-8'))
S=set(a)
print('144 atoms',len(a))
for k in ['file://','base64:','data:','bridge','downloadFile','savePath','Favorite','/userdisk/Favorite/Pictures','copyFile','md5Hex']:
    print('%-28s %s'%(k,k in S))
print([t for t in a if t.startswith('/userdisk')])
print([t for t in a if 'bridge' in t][:6])
