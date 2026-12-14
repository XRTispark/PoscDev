import os, re, subprocess, tempfile

QJSC = r"E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe"
OUT = r"E:\A CODING\LoliCVi\work\_probe_bins"


def build(src, tag, extra):
    d = tempfile.mkdtemp(prefix="m_" + tag + "_")
    open(os.path.join(d, "t.js"), "w", encoding="utf-8", newline="\n").write(src)
    r = subprocess.run([QJSC, "-m"] + extra + ["-N", "tst", "-o", "t.js.c", "-c", "t.js"],
                       cwd=d, capture_output=True)
    c = os.path.join(d, "t.js.c")
    print("===", tag, "rc=", r.returncode, "extra=", extra, r.stderr.decode()[:80])
    if not os.path.exists(c):
        return
    txt = open(c, encoding="latin-1").read()
    # print every non-array line (module name declarations!)
    for line in txt.split("\n"):
        if line.strip() and "0x" not in line:
            print("    |", line[:160])
    m = re.search(r"const uint8_t\s+\w+\[\d+\]\s*=\s*\{(.*?)\};", txt, re.S)
    if m:
        data = bytes(int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{2})", m.group(1)))
        open(os.path.join(OUT, tag + ".bin"), "wb").write(data)
        txt2 = "".join(chr(c) if 32 <= c < 127 else "." for c in data)
        print("    bytes=%d" % len(data))
        print("    txt:", txt2[:400])
        for s in [b"aaa", b"bbb", b"global", b"zzz"]:
            if s in data:
                print("    contains", s)


build("import a from 'aaa';\nconsole.log(a);\n", "m_aaa_bbb", ["-M", "bbb"])
build("import a from 'aaa';\nconsole.log(a);\n", "m_aaa_aaa", ["-M", "aaa"])
build("import a from 'aaa';\nconsole.log(a);\n", "m_aaa_none2", ["-M", "aaa", "-M", "bbb"])
