# -*- coding: utf-8 -*-
import zipfile,json,struct
zo=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr')
mo=json.loads(zo.read('manifest.json').decode('utf-8'))
zu=zipfile.ZipFile(r'projects\randompic\randompic.1.0.0.amr')
mu=json.loads(zu.read('manifest.json').decode('utf-8'))
ko=set(mo['props']['addDesktop']); ku=set(mu['props']['addDesktop'])
print("official n=%d ours n=%d"%(len(ko),len(ku)))
print("only-official:",sorted(ko-ku))
print("only-ours:",sorted(ku-ko))
print("plum in official:", 'plum_platform' in ko, " plum in ours:", 'plum_platform' in ku)
# icon info
def png(d):
    w,h=struct.unpack('>II',d[16:24]); return w,h,d[24],d[25]
print("official icon:",png(zo.read('app_icon.png')))
print("ours icon:",png(zu.read('app_icon.png')))
for n in ['libs/arm-s6/libjsapi_penguard.so','libs/arm-s61/libjsapi_penguard.so','libs/arm-s62/libjsapi_penguard.so','libs/arm-s6pro/libjsapi_penguard.so']:
    d=zo.read(n); print("%-42s size=%d machine=%d class=%d"%(n,len(d),struct.unpack_from('<H',d,18)[0],d[4]))
