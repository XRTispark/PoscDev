import os, re, subprocess, tempfile

QJSC = r"E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe"
OUT = r"E:\A CODING\LoliCVi\work\_probe_bins"

SRC = "import gm from 'global';\nconsole.log(typeof gm, !!gm);\n"

for tag, extra in [("c_none", []), ("c_bridge", ["-M", "bridge"]), ("c_global", ["-M", "global"]),
                   ("c_both", ["-M", "bridge", "-M", "global"])]:
    d = tempfile.mkdtemp(prefix="c_" + tag + "_")
    p = os.path.join(d, "t.js")
    open(p, "w", encoding="utf-8", newline="\n").write(SRC)
    r = subprocess.run([QJSC, "-m"] + extra + ["-N", "tst", "-o", "t.js.c", "-c", "t.js"],
                       cwd=d, capture_output=True)
    c = os.path.join(d, "t.js.c")
    print("===", tag, "rc=", r.returncode, r.stderr.decode()[:80])
    if os.path.exists(c):
        txt = open(c, encoding="utf-8", errors="replace").read()
        open(os.path.join(OUT, tag + ".c"), "w", encoding="utf-8").write(txt)
        # print non-array lines
        for line in txt.split("\n"):
            if "0x" in line and len(line) > 200:
                continue
            if line.strip():
                print("   ", line[:160])
