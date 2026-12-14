# -*- coding: utf-8 -*-
import zipfile,struct,hashlib
z=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr')
d=z.read('libs/arm64/libjsapi_penguard.so')
print("arm64 size",len(d),"class",d[4],"machine",struct.unpack_from('<H',d,18)[0])
# section header offsets differ for ELF64
e_shoff=struct.unpack_from('<Q',d,0x28)[0]; es=struct.unpack_from('<H',d,0x3a)[0]; n=struct.unpack_from('<H',d,0x3c)[0]; si=struct.unpack_from('<H',d,0x3e)[0]
print("shoff",e_shoff,"entsize",es,"num",n,"shstrndx",si)
secs=[]
for i in range(n):
    o=e_shoff+i*es
    f=struct.unpack_from('<IIQQQQIIQQ',d,o)
    secs.append(f)
sh=secs[si]
def sn(x):
    e=d.index(b'\0',sh[4]+x); return d[sh[4]+x:e].decode()
by={sn(s[0]):s for s in secs}
dyn=by.get('.dynamic'); dstr=by.get('.dynstr')
out=[]
for i in range(dyn[5]//16):
    tag,val=struct.unpack_from('<qQ',d,dyn[4]+i*16)
    if tag==1:
        e=d.index(b'\0',dstr[4]+val); out.append(d[dstr[4]+val:e].decode())
    if tag==0: break
print("arm64 NEEDED:",out)
for p in ['libs/libjsapi_penguard.so','libs/arm-s6pro/libjsapi_penguard.so','libs/arm-s62/libjsapi_penguard.so','libs/arm-plum/libjsapi_penguard.so','libs/arm-a62/libjsapi_penguard.so']:
    b=z.read(p); print("%-42s md5=%s size=%d"%(p,hashlib.md5(b).hexdigest()[:12],len(b)))
