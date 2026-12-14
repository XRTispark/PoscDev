import zipfile, re
amr = r"E:\A CODING\LoliCVi\releases\x7p\8001687764241362.0_5_64.amr"
z = zipfile.ZipFile(amr)
for t in ["libs/libjsapi_framelab.so","libs/libjsapi_labcores.so"]:
    data = z.read(t)
    print("\n===== %s (%d bytes) ALL STRINGS =====" % (t, len(data)))
    strs = re.findall(rb"[ -~]{4,}", data)
    for s in strs:
        print("  ", s.decode("ascii","replace")[:200])