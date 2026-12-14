import hashlib, os

targets = [
    r"C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr",
    r"E:\A CODING\LoliCVi\releases\cvi\randompic144_fspatch.amr",
    r"E:\A CODING\LoliCVi\releases\cvi\randompic144_withbridge.amr",
    r"E:\A CODING\LoliCVi\releases\cvi\随机图144_withbridge.amr",
    r"E:\A CODING\LoliCVi\tools\mock_store\files\8001793430496591__随机图片-和谐.amr",
    r"E:\A CODING\LoliCVi\projects\randompic\randompic.1.0.0.amr",
    r"E:\A CODING\LoliCVi\tools\mock_store\files\8001793430497120__randompic.amr",
]
for p in targets:
    b = open(p, "rb").read()
    print("%-58s %8d  %s" % (os.path.basename(p)[:58], len(b), hashlib.md5(b).hexdigest()))
