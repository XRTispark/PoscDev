import zipfile,json
for p in [r'releases\cvi\randompic.1.0.0.amr']:
    z=zipfile.ZipFile(p); m=json.loads(z.read('manifest.json').decode('utf-8'))
    ad=m.get('props',{}).get('addDesktop',{})
    print(p,"keys=",len(ad),"s6pro=",'s6pro_platform' in ad, "s6=",'s6_platform' in ad)
    print(sorted(ad.keys()))
