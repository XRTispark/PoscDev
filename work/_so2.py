p = r"E:\A CODING\LoliCVi\work\loli_ref\libjsapi_bridge.so"
b = open(p, "rb").read()
print("size", len(b))
for s in ["Global", "startTextEdit", "textEditFinished", "closeTextEdit", "editConfirmed", "Spell", "RimeIme", "global"]:
    a = b.count(s.encode())
    u = b.count(s.encode("utf-16-le"))
    print("%-18s ascii=%-3d utf16le=%d" % (s, a, u))
# list all jsa module registrations: look for custom_init_jsapis nearby names
i = b.find(b"custom_init_jsapis")
print("\ninit at", hex(i))
print(repr(b[i - 200:i + 600]))
