import os

OUT = r"E:\A CODING\LoliCVi\work\_probe_bins"
for f in ["lit_global.bin", "lit_globax.bin", "prop_global.bin", "imp_global_var.bin"]:
    p = os.path.join(OUT, f)
    if not os.path.exists(p):
        print(f, "missing")
        continue
    b = open(p, "rb").read()
    print(f, len(b))
    print("  hex:", b.hex(" "))
    print("  txt:", "".join(chr(c) if 32 <= c < 127 else "." for c in b))
    print()
