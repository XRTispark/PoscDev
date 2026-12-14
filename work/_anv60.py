# -*- coding: utf-8 -*-
import zipfile,json,hashlib,glob,os
for p in glob.glob(r'C:\Users\34784\Downloads\*随机图片*.amr')+glob.glob(r'pstoredownload\*随机图片*.amr'):
    raw=open(p,'rb').read()
    print(os.path.basename(p), len(raw), hashlib.md5(raw).hexdigest()[:12])
    try:
        z=zipfile.ZipFile(p); m=json.loads(z.read('manifest.json').decode('utf-8'))
        print("   name",m['appName'],"ver",m['version'],"appid",m['appid'],"entries",len(z.namelist()),"cert",len(m['cert']),
              "app.js.bin",len(z.read('app.js.bin')))
    except Exception as e:
        print("   ZIP ERR",e)
