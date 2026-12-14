import zipfile,json,glob
for p in glob.glob(r'projects\randompic\*.amr'):
    z=zipfile.ZipFile(p); m=json.loads(z.read('manifest.json').decode('utf-8'))
    ad=m.get('props',{}).get('addDesktop',{})
    print(p,"version=",m.get('version'),"keys=",len(ad),"s6pro=",'s6pro_platform' in ad,"s6=",'s6_platform' in ad)
