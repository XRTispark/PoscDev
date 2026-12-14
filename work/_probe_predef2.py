import os, re, subprocess, tempfile

QJSC = r"E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe"


def build(src, tag):
    d = tempfile.mkdtemp(prefix="p_" + tag + "_")
    open(os.path.join(d, "t.js"), "w", encoding="utf-8", newline="\n").write(src)
    r = subprocess.run([QJSC, "-m", "-N", "tst", "-o", "t.js.c", "-c", "t.js"],
                       cwd=d, capture_output=True)
    c = os.path.join(d, "t.js.c")
    data = b""
    if os.path.exists(c):
        txt = open(c, encoding="latin-1").read()
        m = re.search(r"const uint8_t\s+\w+\[\d+\]\s*=\s*\{(.*?)\};", txt, re.S)
        if m:
            data = bytes(int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{2})", m.group(1)))
    return data


# quickjs-atom.h 的预定义原子（若理论成立，这些都应在 atom 表里缺席）
PREDEF = ["null", "false", "true", "if", "else", "return", "global", "globalThis",
          "length", "name", "prototype", "undefined", "constructor", "get", "set",
          "valueOf", "toString", "eval", "arguments", "join", "test"]

print("%-14s %-6s %-6s" % ("name", "len", "inbin"))
for n in PREDEF:
    src = "var o = {}; o.%s;\n" % n if n.isidentifier() and n not in ("if", "else", "return", "null", "false", "true", "eval") else "var s='%s'; console.log(s);\n" % n
    d = build(src, re.sub(r"\W", "_", n))
    print("%-14s %-6d %-6s" % (n, len(d), "YES" if n.encode() in d else "no"))
