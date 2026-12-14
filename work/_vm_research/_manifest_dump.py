import zipfile, json, hashlib
amr = r"E:\A CODING\LoliCVi\releases\x7p\8001687764241362.0_5_64.amr"
z = zipfile.ZipFile(amr)
m = json.loads(z.read("manifest.json"))
print("top-level keys:", list(m.keys()))
for k,v in m.items():
    if k == "cert":
        print("cert: dict of", len(v), "entries")
    else:
        s = json.dumps(v, ensure_ascii=False)
        print(k, "=", s[:400])
# wrapper and real info
p = r"E:\A CODING\LoliCVi\work\_vm_research\patched.amr"
zp = zipfile.ZipFile(p)
for n in ("assets/runtime/loli-frame-lab", "assets/runtime/loli-frame-lab.real"):
    d = zp.read(n)
    print("PATCH", n, len(d), hashlib.md5(d).hexdigest())