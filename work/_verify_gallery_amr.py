import io, json, zipfile, hashlib

p = r"E:\A CODING\LoliCVi\projects\randompic\randompic.1.0.0.amr"
z = zipfile.ZipFile(p)
names = z.namelist()
print("entries:", names)
m = json.loads(z.read("manifest.json").decode("utf-8-sig"))
print("manifest keys:", list(m.keys()))
print("props.addDesktop platforms:", len(m.get("props", {}).get("addDesktop", {})))
cert = m.get("cert", {})
for k, v in cert.items():
    sz = v.get("size") if isinstance(v, dict) else v
    print("  cert:", k, sz)
idx = z.read("index.js.bin")
print("index.js.bin size:", len(idx), "first byte:", hex(idx[0]))
print("app.js.bin first byte:", hex(z.read("app.js.bin")[0]))
# verify cert sizes match
print("CERT MATCH app:", cert.get("app.js.bin", {}).get("size") == len(z.read("app.js.bin")))
print("CERT MATCH idx:", cert.get("index.js.bin", {}).get("size") == len(idx))
# source-level sanity
src = io.open(r"E:\A CODING\LoliCVi\projects\randompic\pages\index\index.js", "r", encoding="utf-8").read()
for k in ["ALBUM_DIR", "SAVE_DIRS", "openGallery", "scanGallery", "galleryCycleScheme",
          "applyGalleryStage", "gallerySchemeName", "file://", "base64://", "data:"]:
    print("  src has", k, ":", k in src)
print("  src NO armGalleryTimer:", "armGalleryTimer" not in src)
print("  src NO galleryTimer:", "galleryTimer" not in src)
print("  src NO GALLERYPROBE:", "GALLERYPROBE" not in src)
print("  src NO VERIFY/SAVEPROBE:", "SAVEPROBE" not in src and "var VERIFY" not in src)
