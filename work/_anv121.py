# -*- coding: utf-8 -*-
import sys,zipfile,hashlib
sys.path.insert(0,r'tools\analyze')
import qjs_atoms_v2 as q
for p in [r'tools\mock_store\files\8001793430496591__随机图片-和谐.amr',
          r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr',
          r'releases\cvi\randompic144_fspatch.amr']:
    z=zipfile.ZipFile(p)
    print('==',p)
    print('  ',z.namelist()[:6])
    for n in z.namelist():
        if n.endswith('.bin'):
            d=z.read(n)
            try: items,end,cnt=q.parse_items(d)
            except Exception as e: print('   ',n,'parse fail',e); continue
            S=set(t for t,_,_ in items)
            print('   %-16s atoms=%-5d lolicon=%-5s endpoint=%s'%(n,cnt,'lolicon' in S,'https://api.lolicon.app/setu/v2' in S))
