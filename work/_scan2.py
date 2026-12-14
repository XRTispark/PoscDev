import os

paths = {
    "official_2156_app": r"E:\A CODING\LoliCVi\work\_rp2156_x\app.js.bin",
    "rp144_app": r"E:\A CODING\LoliCVi\work\_rp144_x\app.js.bin",
    "kb2089": r"E:\A CODING\LoliCVi\work\device_2089\a\tools_keyboard.js.bin",
    "mine_index": r"E:\A CODING\LoliCVi\projects\randompic\index.js.bin",
}
for k, p in paths.items():
    if not os.path.exists(p):
        print(k, "missing", p)
        continue
    b = open(p, "rb").read()
    print("===", k, len(b))
    for s in [b"global", b"globalModule", b"Global", b"js_modules", b"events", b"qjs-dbus", b"util", b"bridge", b"npage", b"startTextEdit", b"import-timeout", b"require"]:
        print("   %-16s %d" % (s.decode(), b.count(s)))
