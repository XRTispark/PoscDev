# -*- coding: utf-8 -*-
import sys
sys.path.insert(0,r'tools\analyze')
import qjs_atoms_v2 as q
items,end,cnt=q.parse_items(open(r'projects\randompic\index.js.bin','rb').read())
S=set(t for t,_,_ in items)
print('cnt',cnt,'end',end)
for k in ['bridge','__bridge','file://','base64:','data:','/userdisk/Favorite/Pictures','/userdisk/Pictures','downloadFile','savePath']:
    print('%-30s %s'%(k,k in S))
print([t for t in S if 'bridge' in t][:10])
print([t for t in S if t.startswith('/userdisk')][:12])
