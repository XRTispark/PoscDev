# -*- coding: utf-8 -*-
import zipfile,re,io,hashlib
p=r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr'
z=zipfile.ZipFile(p)
so=z.read('libs/libjsapi_penguard.so')
print("arm(28772) size",len(so),"md5",hashlib.md5(so).hexdigest())
print("arm-a62(22840) md5",hashlib.md5(z.read('libs/arm-a62/libjsapi_penguard.so')).hexdigest())
print("arm64(38016) md5",hashlib.md5(z.read('libs/arm64/libjsapi_penguard.so')).hexdigest())
# elf arch
for n in ['libs/libjsapi_penguard.so','libs/arm64/libjsapi_penguard.so']:
    d=z.read(n)
    print(n,"class=%d machine=%d"%(d[4],int.from_bytes(d[18:20],'little')))
    strs=set()
    for m in re.finditer(rb'[ -~]{5,}',d):
        t=m.group().decode()
        strs.add(t)
    key=[t for t in strs if re.search(r'(?i)jsapi|module|bridge|fs|file|shell|export|register|guard|entry|LOLI|Create',t)]
    print("  key strings:",len(key))
    for t in sorted(key)[:45]: print("   ",t)
