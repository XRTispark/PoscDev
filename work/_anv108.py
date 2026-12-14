import zipfile
d=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr').read('app.js.bin')
print(d[:6].hex(' '))
d2=zipfile.ZipFile(r'C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr').read('app.js.bin')
print(d2[:6].hex(' '))
