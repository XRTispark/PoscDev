# -*- coding: utf-8 -*-
"""复现验证：用 patch_fs_atom.py 的算法重建，看能否得到设备上那份的确切字节。"""
import os, json, zipfile, hashlib

SRC_DIR = r"E:\A CODING\LoliCVi\work\pkg_144_clean"
SO = r"E:\A CODING\LoliCVi\work\loli_ref\libjsapi_bridge.so"
OUT = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591\_repro_fspatch.amr"
DEVICE = r"C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr"


def md5(b):
    return hashlib.md5(b).hexdigest()


js = bytearray(open(os.path.join(SRC_DIR, "app.js.bin"), "rb").read())
print("src app.js.bin md5:", md5(bytes(js)))
hits = []
i = 0
while True:
    j = js.find(b"\x04fs", i)
    if j < 0:
        break
    hits.append(j)
    i = j + 1
print("hits:", ["0x%x" % h for h in hits])
js[hits[0]:hits[0] + 3] = b"\x04ok"
print("patched md5:", md5(bytes(js)))

files = {
    "app.js.bin": bytes(js),
    "app_icon.png": open(os.path.join(SRC_DIR, "app_icon.png"), "rb").read(),
    "libs/libjsapi_bridge.so": open(SO, "rb").read(),
}
mp = os.path.join(SRC_DIR, "manifest.json")
manifest = json.loads(open(mp, "rb").read().decode("utf-8-sig"))
manifest["cert"] = {k: {"size": len(v), "md5": md5(v)} for k, v in files.items()}

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False))
    for k, v in files.items():
        z.writestr(k, v)

a = open(OUT, "rb").read()
b = open(DEVICE, "rb").read()
print("\nrepro : %d B %s" % (len(a), md5(a)))
print("device: %d B %s" % (len(b), md5(b)))
print("byte-identical:", a == b)
if a != b:
    print("manifest identical:", zipfile.ZipFile(OUT).read("manifest.json") ==
          zipfile.ZipFile(DEVICE).read("manifest.json"))
