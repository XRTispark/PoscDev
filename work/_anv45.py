# -*- coding: utf-8 -*-
import zipfile,struct
z=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr')
names=z.namelist()
print("entries=%d"%len(names))
libs=[n for n in names if n.startswith('libs/')]
print("libs entries=%d"%len(libs))
print("non-libs:",[n for n in names if not n.startswith('libs/')])
def needed(d):
    e_shoff=struct.unpack_from('<I',d,0x20)[0]; es=struct.unpack_from('<H',d,0x2e)[0]; n=struct.unpack_from('<H',d,0x30)[0]; si=struct.unpack_from('<H',d,0x32)[0]
    secs=[]
    for i in range(n):
        o=e_shoff+i*es
        f=struct.unpack_from('<IIIIIIIIII',d,o)
        secs.append(f)
    sh=secs[si]
    def sn(x):
        e=d.index(b'\0',sh[4]+x); return d[sh[4]+x:e].decode()
    by={sn(s[0]):s for s in secs}
    dyn=by.get('.dynamic'); dstr=by.get('.dynstr')
    out=[]
    for i in range(dyn[5]//8):
        tag,val=struct.unpack_from('<iI',d,dyn[4]+i*8)
        if tag==1:
            e=d.index(b'\0',dstr[4]+val); out.append(d[dstr[4]+val:e].decode())
        if tag==0: break
    return out
for p in ['libs/libjsapi_penguard.so','libs/arm-s6pro/libjsapi_penguard.so','libs/arm64/libjsapi_penguard.so']:
    d=z.read(p)
    print("\n%s size=%d NEEDED=%s"%(p,len(d),needed(d)))
    print("  e_flags=0x%x  machine=%d class=%d"%(struct.unpack_from('<I',d,0x24)[0],struct.unpack_from('<H',d,18)[0],d[4]))
# compare arm vs arm-s6pro bytes
import hashlib
for p in ['libs/libjsapi_penguard.so','libs/arm-s6pro/libjsapi_penguard.so','libs/arm-s62/libjsapi_penguard.so','libs/arm-plum/libjsapi_penguard.so']:
    d=z.read(p); print(p,"md5",hashlib.md5(d).hexdigest()[:12],"size",len(d))
