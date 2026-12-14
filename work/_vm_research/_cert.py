import zipfile, json
amr = r"E:\A CODING\LoliCVi\releases\x7p\8001687764241362.0_5_64.amr"
z = zipfile.ZipFile(amr)
m = json.loads(z.read("manifest.json"))
cert = m.get("cert", {})
print("cert entries:", len(cert))
print("total zip entries:", len(z.namelist()))
for k in cert:
    if "frame" in k or "runtime" in k or k.endswith(".so") or k.startswith("libs/"):
        print("  CERT:", k, cert[k])
print("--- files NOT in cert ---")
for n in z.namelist():
    if n not in cert and n != "manifest.json":
        print("  ", n)