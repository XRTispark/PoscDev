import zipfile, io, json, hashlib, os

def info(p):
    b = open(p, "rb").read()
    z = zipfile.ZipFile(io.BytesIO(b))
    m = json.loads(z.read("manifest.json").decode("utf-8"))
    return b, z, m

A = r"E:\A CODING\LoliCVi\releases\cvi\随机图144_withbridge.amr"
b, z, m = info(A)
print("=== 随机图144_withbridge.amr (%d B) ===" % len(b))
for i in z.infolist():
    print("  %-40s %9d" % (i.filename, i.file_size))
print("  manifest:", json.dumps(m, ensure_ascii=False)[:300])

print("\n=== 设备包 vs 12-entry 包 条目对比 ===")
b2, z2, m2 = info(r"C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr")
n1 = set(z.namelist()); n2 = set(z2.namelist())
print("  only in 4-entry:", sorted(n1 - n2))
print("  only in 12-entry:", sorted(n2 - n1))
for k in sorted(n1 & n2):
    a1, a2 = z.read(k), z2.read(k)
    print("  %-30s %s  (%s / %s)" % (k, "SAME" if a1 == a2 else "DIFF",
                                      hashlib.md5(a1).hexdigest()[:8], hashlib.md5(a2).hexdigest()[:8]))
