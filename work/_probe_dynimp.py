import os, re, subprocess, tempfile, json, sys

QJSC = r"E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe"
OUT = r"E:\A CODING\LoliCVi\work\_probe_bins"
os.makedirs(OUT, exist_ok=True)

CASES = {
    "dyn": "import('global').then(function(m){console.log('ok '+!!m);})['catch'](function(e){console.log('err '+e);});\n",
    "dyn_race": ("var P=Promise.race([import('global'), new Promise(function(r){setTimeout(function(){r(null);},1500);})]);\n"
                 "P.then(function(m){console.log('m '+!!m);})['catch'](function(e){console.log('e '+e);});\n"),
    "dyn_fs": "import('fs').then(function(m){console.log('fs '+!!m);})['catch'](function(e){console.log('e '+e);});\n",
}


def build(src, tag, extra):
    d = tempfile.mkdtemp(prefix="pb_" + tag + "_")
    p = os.path.join(d, "t.js")
    open(p, "w", encoding="utf-8", newline="\n").write(src)
    r = subprocess.run([QJSC, "-m"] + extra + ["-N", "tst", "-o", "t.js.c", "-c", "t.js"],
                       cwd=d, capture_output=True)
    c = os.path.join(d, "t.js.c")
    data = b""
    if os.path.exists(c):
        txt = open(c, encoding="latin-1").read()
        m = re.search(r"const uint8_t\s+\w+\[\d+\]\s*=\s*\{(.*?)\};", txt, re.S)
        if m:
            data = bytes(int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{2})", m.group(1)))
    if data:
        open(os.path.join(OUT, tag + ".bin"), "wb").write(data)
    print("%-10s rc=%d bytes=%d stderr=%s" % (tag, r.returncode, len(data),
                                              r.stderr.decode("utf-8", "replace").strip()[:160]))
    return data


for tag, src in CASES.items():
    build(src, tag, [])

print()
sys.path.insert(0, r"E:\A CODING\LoliCVi\tools\analyze")
for tag in CASES:
    p = os.path.join(OUT, tag + ".bin")
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        print(tag, "no bin")
        continue
    subprocess.run([sys.executable, r"E:\A CODING\LoliCVi\tools\analyze\qjs_atoms_v2.py",
                    p, "--json", p + ".json"], capture_output=True)
    jp = p + ".json"
    if os.path.exists(jp):
        atoms = json.load(open(jp, encoding="utf-8"))
        k = list(atoms.keys())[0]
        print(tag, "->", atoms[k])
