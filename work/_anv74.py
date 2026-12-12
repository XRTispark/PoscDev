# -*- coding: utf-8 -*-
import zipfile,re
z=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr')
for n in ['libs/libjsapi_penguard.so','libs/arm64/libjsapi_penguard.so']:
    d=z.read(n)
    strs=[s.decode('latin-1') for s in re.findall(rb'[\x20-\x7e]{4,}',d)]
    api=[s for s in strs if s in ('probe','statPath','listDir','makeDirs','copyFile','removePath','readText','writeText','run','chmodPath','md5Hex','freeSpace','runDetached','srvAlive','srvStop','readAt','runUserScript')]
    print(n,"api",sorted(set(api)))
    print("   init log:",[s for s in strs if 'functions' in s])
    print("   refused:",len([s for s in strs if 'refused' in s]),[s for s in strs if 'refused' in s][:6])
    print("   paths:",[s for s in strs if s.startswith('/userdisk')][:8])
