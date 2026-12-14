import zipfile, re
amr = r"E:\A CODING\LoliCVi\releases\x7p\8001687764241362.0_5_64.amr"
z = zipfile.ZipFile(amr)
for t in ["assets/runtime/loli-frame-lab","libs/libjsapi_framelab.so"]:
    data = z.read(t)
    print("\n===== %s (%d bytes) =====" % (t, len(data)))
    kw = re.compile("(channel|display|owner|drm|spawn|socket|/dev/|EGL|GLES|KMS|card|takeover|borrow|pen|direct|ready|timeout|fail|refus|fb|frame|present|bitmap|config|cfg)".encode(), re.I)
    strs = re.findall(rb"[ -~]{6,}", data)
    seen=set()
    for s in strs:
        if kw.search(s):
            d=s.decode("ascii","replace")
            if d not in seen:
                seen.add(d); print("  ", d[:220])