# -*- coding: utf-8 -*-
"""从 883 个 atom 里还原真实 API 面与运行时依赖判断。"""
import json, re

atoms = json.load(open(r"E:\A CODING\LoliCVi\work\harmony_8001793430496591\atoms_v2.json", encoding="utf-8"))

KEYS = ["jsapi", "falcon", "shell", "exec", "http", "request", "download", "storage",
        "file", "fs", "bridge", "native", "curl", "ffmpeg", "writeFile", "readFile",
        "getStorage", "setStorage", "downloadFile", "onLoad", "props", "require"]

print("=== atoms mentioning runtime APIs ===")
for i, a in enumerate(atoms):
    low = a.lower()
    if any(k.lower() in low for k in KEYS) and len(a) < 200:
        print("%4d| %s" % (i, a.replace("\n", "\\n")[:190]))
