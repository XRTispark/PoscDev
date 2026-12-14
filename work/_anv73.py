# -*- coding: utf-8 -*-
import importlib.util,zipfile,io
spec=importlib.util.spec_from_file_location("q",r"tools\analyze\qjs_atoms_v2.py")
q=importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
d=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr').read('app.js.bin')
r=q.parse(d)
print(type(r), r if not isinstance(r,tuple) else [type(x) for x in r])
if isinstance(r,tuple):
    print("tuple len",len(r))
    for x in r[:3]: print("  ",type(x).__name__, (len(x) if hasattr(x,'__len__') else x))
