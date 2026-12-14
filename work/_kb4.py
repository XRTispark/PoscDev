import json
b = r"E:\A CODING\LoliCVi\work\device_2089\a\tools_keyboard.js.bin"
d = json.load(open(b + ".json", encoding="utf-8"))
a = d[list(d.keys())[0]]
print("=== 1400..1420 (Spell) ===")
for i in range(1400, 1422):
    print("[%4d] %r" % (i, a[i]))
print("=== 1770..1800 (kbReq / ext) ===")
for i in range(1765, 1800):
    print("[%4d] %r" % (i, a[i]))
print("=== 1890..1930 (kbCaller) ===")
for i in range(1890, 1935):
    print("[%4d] %r" % (i, a[i]))
