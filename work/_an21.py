A = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591\_repro_ts.amr"
B = r"C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr"
a = open(A, "rb").read()
b = open(B, "rb").read()
for off in [2809915, 2809974, 2810030, 2810088]:
    print("off %d (0x%x)  repro=%s  device=%s" % (off, off, a[off:off+8].hex(), b[off:off+8].hex()))
print("\nrepro tail:", a[-120:].hex())
print("device tail:", b[-120:].hex())
print("\nrepro cd hdr:", a[2809880:2809960])
print("device cd hdr:", b[2809880:2809960])
