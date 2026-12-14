import zipfile
d=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr').read('app.js.bin')
print(d[:64].hex(' '))
print(repr(d[:64]))
print("last 40:",d[-40:].hex(' '))
