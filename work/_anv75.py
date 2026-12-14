# -*- coding: utf-8 -*-
import importlib.util,zipfile
spec=importlib.util.spec_from_file_location("q",r"tools\analyze\qjs_atoms_v2.py")
q=importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
for p in [r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr', r'C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr']:
    d=zipfile.ZipFile(p).read('app.js.bin')
    at,end,flag,n= q.parse(d)
    print(p.split('\\')[-1], "| atoms",len(at),"| table_end",end,"| flag",repr(flag),"| n?",n,"| body",len(d)-end, "| tag",hex(d[0]))
