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
    raw = data.decode("latin-1") if data else ""
    print("%-16s rc=%d bytes=%d global=%s globax=%s stderr=%s" % (
        tag, r.returncode, len(data), "global" in raw, "globax" in raw,
        r.stderr.decode("utf-8", "replace").strip()[:100]))
    return data


CASES = [
    ("lit_global", "var s='global'; console.log(s);\n", []),
    ("lit_globax", "var s='globax'; console.log(s);\n", []),
    ("imp_globax", "import('globax').then(function(m){})['catch'](function(e){});\n", []),
    ("imp_global_var", "var s='global';\nimport(s).then(function(m){})['catch'](function(e){});\n", []),
    ("prop_global", "var o={global:1}; console.log(o.global);\n", []),
]

for tag, src, extra in CASES:
    build(src, tag, extra)
