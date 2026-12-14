# -*- coding: utf-8 -*-
import zipfile,re
d=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr').read('libs/libjsapi_penguard.so')
cand=['probe','statPath','listDir','makeDirs','copyFile','removePath','readText','writeText','run','chmodPath','md5Hex','freeSpace','runDetached','srvAlive','srvStop','readAt','runUserScript','is64','abi','findPenTipEvent']
strs=set(s.decode('latin-1') for s in re.findall(rb'[\x00-\x7e]{2,}',d))
for c in cand:
    # look for exact NUL-terminated occurrence
    print("%-16s exact-string-in-so=%s"%(c, c.encode()+b'\x00' in d))
