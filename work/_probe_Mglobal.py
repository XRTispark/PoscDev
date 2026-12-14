import os, re, subprocess, tempfile, json, sys

QJSC = r"E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe"
OUT = r"E:\A CODING\LoliCVi\work\_probe_bins"
ANALYZE = r"E:\A CODING\LoliCVi\tools\analyze\qjs_atoms_v2.py"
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
    err = r.stderr.decode("utf-8", "replace").strip()[:120]
    print("%-18s rc=%d bytes=%d stderr=%s" % (tag, r.returncode, len(data), err))
    return data


CASES = [
    ("g_static_M", "import g from 'global';\nconsole.log(!!g);\n", ["-M", "global"]),
    ("g_static_MB", "import g from 'global';\nimport b from 'bridge';\nconsole.log(!!g, !!b);\n", ["-M", "bridge", "-M", "global"]),
    ("g_static_MBG", "import g from 'global';\nimport b from 'bridge';\nconsole.log(!!g, !!b);\n", ["-M", "bridge,global"]),
]

for tag, src, extra in CASES:
    build(src, tag, extra)

print()
for tag, _, _ in CASES:
    p = os.path.join(OUT, tag + ".bin")
    if not os.path.exists(p):
        print(tag, "no bin")
        continue
    jp = p + ".json"
    subprocess.run([sys.executable, ANALYZE, p, "--json", jp], capture_output=True)
    d = json.load(open(jp, encoding="utf-8"))
    print(tag, "->", d[list(d.keys())[0]])
