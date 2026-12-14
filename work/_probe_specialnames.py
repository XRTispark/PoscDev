import os, re, subprocess, tempfile

QJSC = r"E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe"
OUT = r"E:\A CODING\LoliCVi\work\_probe_bins"
os.makedirs(OUT, exist_ok=True)

NAMES = ["global", "fs", "os", "std", "bridge", "npage", "$falcon", "events", "util",
         "qjs-dbus", "shell", "http", "zzx", "aaa", "jsapi", "storage", "Global"]


def build(src, tag, extra):
    d = tempfile.mkdtemp(prefix="n_" + tag + "_")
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
    return r.returncode, data, r.stderr.decode("utf-8", "replace")[:60]


print("%-12s | %-14s | %-14s" % ("name", "dyn import(lit)", "static -M"))
print("-" * 48)
for n in NAMES:
    src_dyn = "import('%s')['catch'](function(e){});\n" % n
    rc1, d1, e1 = build(src_dyn, "dyn_" + re.sub(r"\W", "_", n), [])
    present1 = n.encode() in d1
    src_st = "import x from '%s';\nconsole.log(x);\n" % n
    rc2, d2, e2 = build(src_st, "st_" + re.sub(r"\W", "_", n), ["-M", n])
    present2 = n.encode() in d2
    print("%-12s | rc=%d %-4s %-5s | rc=%d %-4s %-5s %s" % (
        n, rc1, "Yes" if present1 else "no", len(d1),
        rc2, "Yes" if present2 else "no", len(d2),
        ("ERR:" + e2.strip()[:30]) if rc2 else ""))
