# -*- coding: utf-8 -*-
import zipfile,struct
d=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr').read('app.js.bin')
for off in (11703,23079,2076,27481):
    print("offset",off,"bytes",d[off:off+24].hex(' '))
print()
# try interpret as: u32 fn_count, u16 atom_count?
for off in (11703,23079):
    print(off,"u32",struct.unpack('<I',d[off:off+4])[0],"u16",struct.unpack('<H',d[off:off+2])[0])
