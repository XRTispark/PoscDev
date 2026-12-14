import os, re, subprocess, tempfile, json, sys

QJSC = r"E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe"
OUT = r"E:\A CODING\LoliCVi\work\_probe_bins"
os.makedirs(OUT, exist_ok=True)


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
    print("%-14s rc=%d bytes=%d stderr=%s" % (tag, r.returncode, len(data),
                                              r.stderr.decode("utf-8", "replace").strip()[:120]))
    return data


CASES = [
    ("dyn_names", "import('npage').then(function(m){})['catch'](function(e){});\n"
                  "import('global').then(function(m){})['catch'](function(e){});\n"
                  "import('bridge').then(function(m){})['catch'](function(e){});\n", []),
    ("dyn_global2", "var n='glo'+'bal';\nimport(n).then(function(m){console.log('ok');})['catch'](function(e){console.log('e');});\n", []),
    ("two_M", "import b from 'bridge';\nimport g from 'global';\nconsole.log(!!b, !!g);\n", ["-M", "bridge", "-M", "global"]),
    ("one_M_global", "import g from 'global';\nconsole.log(!!g);\n", ["-M", "global"]),
]

for tag, src, extra in CASES:
    build(src, tag, extra)

print()
sys.path.insert(0, r"E:\A CODING\LoliCVi\tools\analyze")
for tag, src, extra in CASES:
    p = os.path.join(OUT, tag + ".bin")
    if not os.path.exists(p) or os.path.getsize(p) == 0:
        print(tag, "no bin")
        continue
    raw = open(p, "rb").read().decode("latin-1")
    subprocess.run([sys.executable, r"E:\A CODING\LoliCVi\tools\analyze\qjs_atoms_v2.py",
                    p, "--json", p + ".json"], capture_output=True)
    jp = p + ".json"
    atoms = json.load(open(jp, encoding="utf-8"))[list(json.load(open(jp, encoding="utf-8")).keys())[0]] if os.path.exists(jp) else []
    print(tag, "atoms=", atoms)
    print("   raw has npage=%s global=%s bridge=%s" % ("npage" in raw, "global" in raw, "bridge" in raw))
