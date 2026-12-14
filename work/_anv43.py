# -*- coding: utf-8 -*-
import zipfile,json
z=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr')
m=json.loads(z.read('manifest.json').decode('utf-8'))
print("top keys:",list(m.keys()))
print("quickjs:",m.get('quickjs'))
print("props keys:",list(m['props'].keys()))
print("icon:",m.get('icon'),"appName:",m.get('appName'),"version:",m.get('version'),"appid:",m.get('appid'))
print("\ncert entries:",len(m['cert']))
# any bench/engine/other props?
for k,v in m['props'].items():
    if k!='addDesktop': print(k,"=",json.dumps(v,ensure_ascii=False)[:400])
# our manifest
z2=zipfile.ZipFile(r'projects\randompic\randompic.1.0.0.amr')
m2=json.loads(z2.read('manifest.json').decode('utf-8'))
print("\nOUR top keys:",list(m2.keys()))
print("OUR quickjs:",m2.get('quickjs'), "props keys:",list((m2.get('props') or {}).keys()))
print("OUR cert entries:",len(m2.get('cert') or {}))
