# -*- coding: utf-8 -*-
import importlib.util,zipfile,re,io
spec=importlib.util.spec_from_file_location("q",r"tools\analyze\qjs_atoms_v2.py")
q=importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
at,_,_,_=q.parse(zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr').read('app.js.bin'))
cjk=[x for x in at if re.search(r'[\u4e00-\u9fff]',x)]
print("total atoms",len(at),"cjk",len(cjk))
io.open(r'work\_rp2156_atoms_v3.txt','w',encoding='utf-8',newline='\n').write("\n".join("%4d\t%s"%(i,x) for i,x in enumerate(at)))
print("\n".join(cjk[:160]))
