import os, re, subprocess, tempfile

QJSC = r"E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe"
OUT = r"E:\A CODING\LoliCVi\work\_probe_bins"


def build(src, tag, extra):
    d = tempfile.mkdtemp(prefix="g2_" + tag + "_")
    open(os.path.join(d, "t.js"), "w", encoding="utf-8", newline="\n").write(src)
    r = subprocess.run([QJSC, "-m"] + extra + ["-N", "tst", "-o", "t.js.c", "-c", "t.js"],
                       cwd=d, capture_output=True)
    c = os.path.join(d, "t.js.c")
    data = b""
    if os.path.exists(c):
        txt = open(c, encoding="latin-1").read()
        m = re.search(r"const uint8_t\s+\w+\[\d+\]\s*=\s*\{(.*?)\};", txt, re.S)
        if m:
            data = bytes(int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{2})", m.group(1)))
            open(os.path.join(OUT, tag + ".bin"), "wb").write(data)
    print("%-22s rc=%d bytes=%d %s" % (tag, r.returncode, len(data), r.stderr.decode()[:60]))
    if data:
        print("    hex:", data[:48].hex(" "))
        for s in [b"global", b"globalModule", b"globax", b"aaa"]:
            if s in data:
                print("    contains", s.decode())


S1 = "import g from 'global';\nconsole.log(typeof g);\n"
S2 = "import('global').then(function(m){console.log(!!m);})['catch'](function(e){});\n"
S3 = "var s='global';\nconsole.log(s);\n"

build(S1, "v2_static_M_global", ["-M", "global"])
build(S1, "v2_static_noM", [])
build(S2, "v2_dyn_M_global", ["-M", "global"])
build(S2, "v2_dyn_noM", [])
build(S3, "v2_lit_M_global", ["-M", "global"])
