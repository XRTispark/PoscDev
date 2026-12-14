import json, os, subprocess, sys
ANALYZE = r"E:\A CODING\LoliCVi\tools\analyze\qjs_atoms_v2.py"
for b in [r"E:\A CODING\LoliCVi\work\dsh-fix\app.final.js.bin",
          r"E:\A CODING\LoliCVi\work\dsh-fix\app.js.bin"]:
    jp = b + ".json"
    if not os.path.exists(jp):
        subprocess.run([sys.executable, ANALYZE, b, "--json", jp], capture_output=True)
    d = json.load(open(jp, encoding="utf-8"))
    a = d[list(d.keys())[0]]
    print("===", os.path.basename(b), "n=", len(a))
    print("   head:", a[:12])
    # locate 'global' atoms
    for i, x in enumerate(a):
        if isinstance(x, str) and x.strip() == "global":
            print("   [%d] exact 'global'" % i)
