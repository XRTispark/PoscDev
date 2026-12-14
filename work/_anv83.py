# -*- coding: utf-8 -*-
import importlib.util,zipfile,re
spec=importlib.util.spec_from_file_location("q",r"tools\analyze\qjs_atoms_v2.py")
q=importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
at,_,_,_=q.parse(zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr').read('app.js.bin'))
for kw in ['fsScale','fullscreen','search','saveDir','updState','imgUrl','curSource','bigPath']:
    hits=[x for x in at if kw in x]
    print("%-12s hits=%d %s"%(kw,len(hits),[h[:80] for h in hits[:4]]))
print("\nlast 12 atoms:",at[-12:])
print("\natoms 300-320:",at[300:320])
