import zipfile, io, json, hashlib, struct, os

SRC = r"C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr"
b = open(SRC, "rb").read()
z = zipfile.ZipFile(io.BytesIO(b))
man = json.loads(z.read("manifest.json").decode("utf-8"))

print("=== cert 校验（逐项比对实际内容） ===")
for name, meta in man["cert"].items():
    if name not in z.namelist():
        print("  MISSING", name)
        continue
    data = z.read(name)
    md5 = hashlib.md5(data).hexdigest()
    print("  %-24s size=%8d cert_size=%8d %s  md5=%s %s" % (
        name, len(data), meta["size"],
        "OK " if len(data) == meta["size"] else "SZ-DIFF",
        md5, "OK" if md5 == meta["md5"] else "MD5-MISMATCH cert=" + meta["md5"]))

print("\n=== ZIP 细节 ===")
for i in z.infolist():
    print("  %-28s raw=%-9d comp=%-9d method=%d crc=%08x" % (
        i.filename, i.file_size, i.compress_size, i.compress_type, i.CRC))

print("\n=== libjsapi_bridge.so 头 ===")
so = z.read("libs/libjsapi_bridge.so")
print("  size", len(so))
print("  magic", so[:4], "class", so[4], "(1=32bit,2=64bit)", "data", so[5], "(1=LE)")
if so[:4] == b"\x7fELF":
    e_machine = struct.unpack_from("<H", so, 18)[0]
    print("  e_type", struct.unpack_from("<H", so, 16)[0], "e_machine", e_machine,
          "(40=ARM, 183=AArch64)")
    shoff = struct.unpack_from("<I", so, 32)[0]
    print("  e_shoff", shoff)
print("  md5", hashlib.md5(so).hexdigest())

print("\n=== 与其他 libjsapi_bridge.so 对比 ===")
cands = []
for root, dirs, files in os.walk(r"E:\A CODING\LoliCVi"):
    if "node_modules" in root or "\\.git" in root:
        continue
    for f in files:
        if f == "libjsapi_bridge.so":
            p = os.path.join(root, f)
            cands.append(p)
for p in cands:
    try:
        h = hashlib.md5(open(p, "rb").read()).hexdigest()
        print("  %-78s %10d %s" % (p, os.path.getsize(p), h))
    except Exception as e:
        print("  ERR", p, e)
