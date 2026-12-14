import zipfile, io, json, hashlib, os, glob

targets = [
    r"C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr",
    r"E:\A CODING\LoliCVi\projects\randompic\randompic.1.0.0.amr",
    r"E:\A CODING\LoliCVi\releases\cvi\randompic144_fspatch.amr",
    r"E:\A CODING\LoliCVi\releases\cvi\randompic144_withbridge.amr",
    r"E:\A CODING\LoliCVi\releases\cvi\随机图144_withbridge.amr",
    r"E:\A CODING\LoliCVi\tools\mock_store\files\8001793430496591__随机图片-和谐.amr",
    r"E:\A CODING\LoliCVi\tools\mock_store\files\8001793430497120__randompic.amr",
]

for p in targets:
    if not os.path.exists(p):
        print("MISSING", p)
        continue
    b = open(p, "rb").read()
    try:
        z = zipfile.ZipFile(io.BytesIO(b))
    except Exception as e:
        print("%-62s NOT ZIP: %s" % (os.path.basename(p), e))
        continue
    names = z.namelist()
    try:
        m = json.loads(z.read("manifest.json").decode("utf-8"))
        ver = m.get("version")
        name = m.get("appName")
        appid = m.get("appid")
    except Exception as e:
        ver = name = appid = "ERR:%s" % e
    js = z.read("app.js.bin") if "app.js.bin" in names else b""
    so = z.read("libs/libjsapi_bridge.so") if "libs/libjsapi_bridge.so" in names else b""
    print("%-46s %8d  v%-7s appid=%-16s entries=%d js=%d/%s so=%d" % (
        os.path.basename(p)[:46], len(b), ver, appid, len(names), len(js),
        hashlib.md5(js).hexdigest()[:8], len(so)))
    print("      appName=%s  keys=%s" % (name, list(m.keys()) if isinstance(m, dict) else "?"))
