import sys, json, os
sys.path.insert(0, r"E:\A CODING\LoliCVi\tools\analyze")

b = r"E:\A CODING\LoliCVi\work\device_2089\a\tools_keyboard.js.bin"
jp = b + ".json"
if not os.path.exists(jp):
    import subprocess
    subprocess.run([sys.executable, r"E:\A CODING\LoliCVi\tools\analyze\qjs_atoms_v2.py", b, "--json", jp], capture_output=True)
d = json.load(open(jp, encoding="utf-8"))
a = d[list(d.keys())[0]]
print("atoms", len(a))
want = ["Global", "global", "getModule", "globalModule", "jsapi", "$falcon", "npage", "require", "bridge", "default", "startTextEdit", "textEditFinished"]
for i, x in enumerate(a):
    if isinstance(x, str) and x in want:
        lo = max(0, i - 4)
        hi = min(len(a), i + 6)
        print("[%4d] %r  ctx=%r" % (i, x, a[lo:hi]))
