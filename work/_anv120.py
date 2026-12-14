# -*- coding: utf-8 -*-
import sys,zipfile
sys.path.insert(0,r'tools\analyze')
import qjs_atoms_v2 as q
p=r'projects\randompic\randompic.1.0.0.amr'
z=zipfile.ZipFile(p)
print(z.namelist())
for n in z.namelist():
    if n.endswith('.bin'):
        d=z.read(n)
        items,end,cnt=q.parse_items(d)
        S=set(t for t,_,_ in items)
        print(n,'atoms',cnt)
        for k in ['lolicon','https://api.lolicon.app/setu/v2','Lolicon','yuki','paugram','alcy']:
            print('   %-40s %s'%(k,k in S))
