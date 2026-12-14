# -*- coding: utf-8 -*-
import zipfile,json
p=r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr'
z=zipfile.ZipFile(p)
m=json.loads(z.read('manifest.json').decode('utf-8'))
ad=m['props']['addDesktop']
print("keys=%d"%len(ad))
print("has s6pro:", 's6pro_platform' in ad, "| has s6:", 's6_platform' in ad, "| has s61:", 's61_platform' in ad, "| has s62:", 's62_platform' in ad)
print("all:", sorted(ad.keys()))
# compare with libs dirs
libs=sorted({i.split('/')[1] for i in z.namelist() if i.startswith('libs/arm') and i.count('/')==2})
print("\nlibs platform dirs=%d"%len(libs))
print(libs)
# diff: dirs without addDesktop key
def tokey(d):
    return d.replace('-','_')+'_platform'
missing=[d for d in libs if tokey(d) not in ad]
print("\ndirs lacking addDesktop key:", missing)
