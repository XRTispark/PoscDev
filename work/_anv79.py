# -*- coding: utf-8 -*-
import zipfile,json,hashlib,os,importlib.util
spec=importlib.util.spec_from_file_location("q",r"tools\analyze\qjs_atoms_v2.py")
q=importlib.util.module_from_spec(spec); spec.loader.exec_module(q)
p=r'projects\randompic\randompic.1.0.0.amr'
raw=open(p,'rb').read()
z=zipfile.ZipFile(p); m=json.loads(z.read('manifest.json').decode('utf-8'))
print("size",len(raw),"md5",hashlib.md5(raw).hexdigest())
print("entries",z.namelist())
print("manifest keys",list(m.keys()),"appid",m['appid'],"ver",m['version'],"icon",repr(m['icon']))
print("props addDesktop",len(m['props']['addDesktop']) if m.get('props') else None)
print("cert",len(m['cert']))
for n in z.namelist():
    if n.endswith('.bin'):
        d=z.read(n)
        try:
            at,end,flag,_=q.parse(d)
            print("  ",n,len(d),"tag",hex(d[0]),"atoms",len(at),"table_end",end,"flag",flag)
        except Exception as e:
            print("  ",n,len(d),"parse err",e)
