# -*- coding: utf-8 -*-
import zipfile,json
p=r'C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr'
z=zipfile.ZipFile(p); m=json.loads(z.read('manifest.json').decode('utf-8'))
print("keys",list(m)); print("appName",m['appName'],"ver",m['version'],"appid",m['appid'],"icon",repr(m.get('icon')))
print("props keys",list(m.get('props',{})),"addDesktop n",len(m.get('props',{}).get('addDesktop',{})))
print("cert",list(m['cert'].keys()) if isinstance(m['cert'],dict) else m['cert'])
print("zip",z.namelist())
