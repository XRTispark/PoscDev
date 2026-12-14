import json, os
b = r"E:\A CODING\LoliCVi\work\device_2089\a\tools_keyboard.js.bin"
d = json.load(open(b + ".json", encoding="utf-8"))
a = d[list(d.keys())[0]]
# print region around kbReq and any 'kb' atoms
for i, x in enumerate(a):
    if isinstance(x, str) and ("kb" in x.lower() or "textEdit" in x or "Spell" in x):
        print("[%4d] %r" % (i, x))
print("=== 1700..1800 ===")
for i in range(1700, 1800):
    print("[%4d] %r" % (i, a[i]))
