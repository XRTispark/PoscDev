import os

OUT = r"E:\A CODING\LoliCVi\work\_probe_bins"
for f in ["imp_Mglobal.bin", "imp_Mglobal_bridge.bin", "imp_Mglobal_ctor.bin", "dyn.bin", "imp_globax.bin"]:
    p = os.path.join(OUT, f)
    b = open(p, "rb").read()
    print("===", f, len(b))
    print("   hex:", b.hex(" "))
    print("   txt:", "".join(chr(c) if 32 <= c < 127 else "." for c in b))
    print("   has 'global':", b"global" in b)
