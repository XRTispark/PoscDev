import json, os
p = r"E:\A CODING\LoliCVi\projects\randompic\index.js.bin"
jp = p + ".json"
if not os.path.exists(jp):
    import subprocess, sys
    subprocess.run([sys.executable, r"E:\A CODING\LoliCVi\tools\analyze\qjs_atoms_v2.py", p, "--json", jp], capture_output=True)
d = json.load(open(jp, encoding="utf-8"))
a = d[list(d.keys())[0]]
print("n=", len(a))
print("head:", a[:8])
for i, x in enumerate(a):
    if isinstance(x, str) and x in ("global", "globalModule", "bridge", "require", "Global", "startTextEdit", "textEditFinished", "apolloTextEditClosed"):
        print("[%4d] %r  ctx=%r" % (i, x, a[max(0, i - 3):i + 4]))
