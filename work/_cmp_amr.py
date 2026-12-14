import os, zipfile, io

for name in ["dsh_C_bin_single.amr", "dsh_D_src_multi.amr", "dsh_E_bin_multi.amr", "dsh_F_global.amr", "dsh_pen_fixed.amr"]:
    p = os.path.join(r"E:\A CODING\LoliCVi\work\dsh-fix", name)
    print("===", name, os.path.getsize(p))
    with zipfile.ZipFile(p) as z:
        for n in z.namelist():
            b = z.read(n)
            print("   %-24s %7d" % (n, len(b)))
            if n.endswith(".bin"):
                for s in [b"global", b"globalModule", b"Global", b"startTextEdit", b"textEditFinished", b"require", b"bridge"]:
                    c = b.count(s)
                    if c:
                        print("        %-18s x%d" % (s.decode(), c))
