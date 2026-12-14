import zipfile,io,os
z=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr')
os.makedirs(r'work\_rp2156_x',exist_ok=True)
open(r'work\_rp2156_x\app.js.bin','wb').write(z.read('app.js.bin'))
print("ok")
