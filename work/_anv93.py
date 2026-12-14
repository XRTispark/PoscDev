# -*- coding: utf-8 -*-
import zipfile
for p,lab in [(r'projects\randompic\randompic.1.0.0.amr','ours'),
              (r'C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr','1.4.4'),
              (r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr','2.15.6')]:
    z=zipfile.ZipFile(p)
    print(lab)
    for i in z.infolist():
        if i.filename.endswith('.so'):
            print("   %-40s stored=%d compressed=%d ratio=%.2f"%(i.filename,i.file_size,i.compress_size,i.file_size/max(1,i.compress_size)))
