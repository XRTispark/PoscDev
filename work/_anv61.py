# -*- coding: utf-8 -*-
import zipfile,io,os
z=zipfile.ZipFile(r'C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr')
open(r'work\_rp144_x\app.js.bin','wb').write(z.read('app.js.bin')) if os.path.isdir(r'work\_rp144_x') else None
