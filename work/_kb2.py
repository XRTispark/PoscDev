import sys, json, os
b = r"E:\A CODING\LoliCVi\work\device_2089\a\tools_keyboard.js.bin"
d = json.load(open(b + ".json", encoding="utf-8"))
a = d[list(d.keys())[0]]
for i in range(1300, 1360):
    print("[%4d] %r" % (i, a[i]))
print("----- 1790..1830 -----")
for i in range(1790, 1832):
    print("[%4d] %r" % (i, a[i]))
