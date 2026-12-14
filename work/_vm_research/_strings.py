import zipfile, re, sys
amr = r"E:\A CODING\LoliCVi\releases\x7p\8001687764241362.0_5_64.amr"
z = zipfile.ZipFile(amr)
names = z.namelist()
targets = [n for n in names if ("framelab" in n.lower()) or ("frame-lab" in n.lower()) or ("frame-gpu" in n.lower()) or n.endswith("libjsapi_bridge.so") or n.endswith("libjsapi_labcores.so")]
print("TARGETS:", targets)
kw = re.compile("(channel|display|owner|drm|spawn|socket|/dev/|EGL|GLES|KMS|card0|takeover|borrow|pen-owner|direct|--assets|--width|--height|Native|timeout|fail|retry|重试|绘制)".encode(), re.I)
for t in targets:
    data = z.read(t)
    print("\n===== %s  (%d bytes) =====" % (t, len(data)))
    strs = re.findall(rb"[ -~]{5,}", data)
    hits = [s.decode("ascii","replace") for s in strs if kw.search(s)]
    for s in hits[:120]:
        print("  ", s[:200])