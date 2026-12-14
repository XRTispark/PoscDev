import zipfile, io, json, hashlib, os

SRC_DIR = r"E:\A CODING\LoliCVi\work\pkg_144_clean"
SO = r"E:\A CODING\LoliCVi\work\loli_ref\libjsapi_bridge.so"
OUT = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591\_repro_ts.amr"
DEVICE = r"C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr"
TS = (2026, 11, 13, 22, 35, 58)


def md5(b):
    return hashlib.md5(b).hexdigest()


js = bytearray(open(os.path.join(SRC_DIR, "app.js.bin"), "rb").read())
j = js.find(b"\x04fs")
js[j:j + 3] = b"\x04ok"

files = [
    ("manifest.json", None),
    ("app.js.bin", bytes(js)),
    ("app_icon.png", open(os.path.join(SRC_DIR, "app_icon.png"), "rb").read()),
    ("libs/libjsapi_bridge.so", open(SO, "rb").read()),
]
manifest = json.loads(open(os.path.join(SRC_DIR, "manifest.json"), "rb").read().decode("utf-8-sig"))
manifest["cert"] = {k: {"size": len(v), "md5": md5(v)} for k, v in files if v is not None}
man_bytes = json.dumps(manifest, indent=2, ensure_ascii=False).encode()


class ZipInfoWithTs(zipfile.ZipInfo):
    pass


with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for k, v in files:
        data = man_bytes if v is None else v
        zi = zipfile.ZipInfo(k, date_time=TS)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.external_attr = 0o600 << 16  # 0x01800000
        z.writestr(zi, data)

a = open(OUT, "rb").read()
b = open(DEVICE, "rb").read()
print("repro : %d B %s" % (len(a), md5(a)))
print("device: %d B %s" % (len(b), md5(b)))
print("BYTE-IDENTICAL:", a == b)
if a != b:
    n = min(len(a), len(b))
    d = [i for i in range(n) if a[i] != b[i]]
    print("diff bytes:", len(d), "first", d[:10])
