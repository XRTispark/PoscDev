import zipfile, json, sys, os

paths = sys.argv[1:] or [
    "artifacts/8001687764241399.3_0_0.20251115.amr",
    "ui/8001687764241399.3_0_0.amr",
]
for p in paths:
    if not os.path.exists(p):
        print("MISSING", p)
        continue
    z = zipfile.ZipFile(p)
    m = json.loads(z.read("manifest.json").decode("utf-8"))
    print("==", p, os.path.getsize(p), "B,", len(z.namelist()), "entries")
    print("  keys:", list(m.keys()))
    print("  props:", json.dumps(m.get("props"), ensure_ascii=False)[:400])
    print("  meta :", json.dumps(m.get("meta"), ensure_ascii=False)[:300])
    print("  cert:", len(m.get("cert", {})), "items")
