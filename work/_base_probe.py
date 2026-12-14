import json, os, subprocess, sys

ANALYZE = r"E:\A CODING\LoliCVi\tools\analyze\qjs_atoms_v2.py"
BINS = [
    r"E:\A CODING\LoliCVi\work\device_2089\a\base-ea6911e5.js.bin",
    r"E:\A CODING\LoliCVi\work\device_2089\a\app.js.bin",
]

for b in BINS:
    jp = b + ".json"
    if not os.path.exists(jp):
        subprocess.run([sys.executable, ANALYZE, b, "--json", jp], capture_output=True)
    if not os.path.exists(jp):
        print("no json", b)
        continue
    d = json.load(open(jp, encoding="utf-8"))
    a = d[list(d.keys())[0]]
    print("===", os.path.basename(b), "atoms", len(a))
    for i, x in enumerate(a):
        if isinstance(x, str) and ("lobal" in x or "startTextEdit" in x or "textEditFinished" in x or x in ("require", "bridge", "jsapi")):
            print("[%4d] %r" % (i, x))
    # raw scan
    raw = open(b, "rb").read()
    for s in [b"global", b"Global", b"startTextEdit", b"textEditFinished"]:
        print("   raw %-16s x%d" % (s.decode(), raw.count(s)))
