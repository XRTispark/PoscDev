import zipfile, json, hashlib, os, struct, sys

DEFAULT_AMR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "8001687764241399.3_0_0.amr")
amr = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_AMR
print("=" * 70)
print("AMR:", amr)
print("size:", os.path.getsize(amr))
print("header:", open(amr, "rb").read(4).hex())

z = zipfile.ZipFile(amr)
names = z.namelist()
print("entries:", len(names))

# manifest
mf = json.loads(z.read("manifest.json"))
print("\n--- manifest ---")
print("appName:", mf.get("appName"))
print("version:", mf.get("version"))
print("appid:", mf.get("appid"))
print("icon:", mf.get("icon"))
print("quickjs:", mf.get("quickjs"))
print("cert count:", len(mf.get("cert", {})))

# verify cert
ok = bad = 0
for rel, info in mf.get("cert", {}).items():
    try:
        data = z.read(rel)
    except KeyError:
        bad += 1; print("  MISSING:", rel); continue
    if len(data) == info["size"] and hashlib.md5(data).hexdigest() == info["md5"]:
        ok += 1
    else:
        bad += 1; print("  MISMATCH:", rel)
print(f"cert verify: {ok} OK / {bad} BAD")

# js.bin tag check
print("\n--- .js.bin tag / atom header ---")
bins = [n for n in names if n.endswith(".js.bin")]
js = [n for n in names if n.endswith(".js") and not n.endswith(".js.bin")]
print("js.bin count:", len(bins), " plain .js count:", len(js))
for n in sorted(bins):
    d = z.read(n)
    tag = d[0]
    # LEB128 atom count after tag
    cnt = 0; shift = 0; i = 1; b = 0
    while True:
        b = d[i]; cnt |= (b & 0x7f) << shift; i += 1
        if not (b & 0x80): break
        shift += 7
    head = d[:min(20, len(d))]
    print(f"  {n:45s} size={len(d):7d} tag=0x{tag:02x} atoms~{cnt}  head={head.hex()}")

print("\n--- sample plain .js (first 3) ---")
for n in sorted(js)[:3]:
    d = z.read(n)
    print(f"  {n:45s} size={len(d):7d} head={d[:16]!r}")

# top-level entries summary
print("\n--- top-level entries ---")
for n in names:
    if "/" not in n:
        print("  ", n)
z.close()
