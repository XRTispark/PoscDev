import zipfile, hashlib
amr = r"E:\A CODING\LoliCVi\releases\x7p\8001687764241362.0_5_64.amr"
z = zipfile.ZipFile(amr)
for n in z.namelist():
    if n.startswith("libs/") or n in ("assets/runtime/loli-frame-lab","assets/runtime/loli-frame-gpu"):
        d = z.read(n)
        print("%-52s %8d  %s" % (n, len(d), hashlib.md5(d).hexdigest()))