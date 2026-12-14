# -*- coding: utf-8 -*-
"""从 v1 字节码里把内嵌 shell 脚本与字符串资源完整抽出来。"""
import re, os, io

OUT = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591"
b = open(os.path.join(OUT, "app.js.bin"), "rb").read()

# QuickJS v1 string bytes are raw; scripts contain \n so the regex must allow \n and \r
pat = rb"[\x20-\x7e\n\r\t]{40,}"
runs = [m.group().decode("latin-1") for m in re.finditer(pat, b)]
print("long runs (>=40):", len(runs))

# pick ones that look like shell
scripts = [s for s in runs if ("#" in s or "curl" in s or "if [" in s or "ffmpeg" in s)]
print("script-like:", len(scripts))

outdir = os.path.join(OUT, "scripts")
os.makedirs(outdir, exist_ok=True)
for i, s in enumerate(scripts):
    p = os.path.join(outdir, "run_%02d.txt" % i)
    open(p, "w", encoding="utf-8", newline="").write(s)
    print("\n===== run_%02d (%d chars) =====" % (i, len(s)))
    print(s[:1500])
