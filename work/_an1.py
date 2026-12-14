import zipfile, io, json, os, sys, hashlib

SRC = r"C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr"
OUT = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591"

os.makedirs(OUT, exist_ok=True)
b = open(SRC, "rb").read()
print("size:", len(b))
print("first16:", b[:16].hex())

z = zipfile.ZipFile(io.BytesIO(b))
names = z.namelist()
print("entries:", len(names))
for i in z.infolist():
    print("  %-46s %8d  %s" % (i.filename, i.file_size, i.date_time))

z.extractall(OUT)
print("\nextracted to", OUT)

m = z.read("manifest.json")
mp = os.path.join(OUT, "manifest.json")
print("\n--- manifest.json raw (%d bytes) ---" % len(m))
txt = m.decode("utf-8", "replace")
print(txt[:4000])
