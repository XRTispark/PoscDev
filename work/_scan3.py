import os

p = r"E:\A CODING\LoliCVi\work\_rp2156_x\app.js.bin"
b = open(p, "rb").read()
i = -1
while True:
    i = b.find(b"global", i + 1)
    if i < 0:
        break
    print("at", i, repr(b[max(0, i - 40):i + 40]))
print("--- interp atoms json, find 'global' ---")
import json
a = json.load(open(r"E:\A CODING\LoliCVi\work\_rp2156_atoms.json", encoding="utf-8"))["app.js.bin"]
for n, x in enumerate(a):
    if isinstance(x, str) and "global" in x:
        print(n, repr(x))
