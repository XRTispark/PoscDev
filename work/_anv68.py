# -*- coding: utf-8 -*-
import zipfile,re,hashlib,collections,struct
z=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr')
names=z.namelist()
libs=[n for n in names if n.startswith('libs/')]
plats=sorted({n.split('/')[1] for n in libs if n.count('/')==2})
print("libs entries",len(libs),"platform dirs",len(plats))
print("root libs:",[n for n in libs if n.count('/')==1])
print("platforms:",plats)
g=collections.defaultdict(list)
for n in libs:
    d=z.read(n); g[(len(d),hashlib.md5(d).hexdigest())].append(n)
for k,v in sorted(g.items(), key=lambda x:-len(x[1])):
    print("  variant size=%d md5=%s count=%d e.g.%s"%(k[0],k[1][:10],len(v),v[0]))
d=z.read('libs/libjsapi_penguard.so')
print("arm ELF class",d[4],"machine",struct.unpack('<H',d[18:20])[0],"len",len(d))
print("has symtab:",b'.symtab' in d)
strs=[s.decode() for s in re.findall(rb'[\x20-\x7e]{6,}',d)]
fns=[s for s in strs if s in ('probe','statPath','listDir','makeDirs','copyFile','removePath','readText','writeText','run','chmodPath','md5Hex','freeSpace','runDetached','srvAlive','srvStop','readAt','runUserScript')]
print("penguard api count",len(set(fns)),sorted(set(fns)))
dn=[s for s in strs if s.startswith('lib') and ('.so' in s)]
print("NEEDED:",sorted(set(dn))[:12])
