import struct, os
from PIL import Image
base = r"E:\A CODING\LoliCVi\work\_vm_research"
for name in ("lab_selftest.png","lab_canvas.png","lab_direct.png"):
    p = os.path.join(base, name)
    d = open(p,"rb").read()
    print(name, len(d), "header:", d[:16])
    # BMP?
    if d[:2] == b"BM":
        off = struct.unpack_from("<I", d, 10)[0]
        w,h = struct.unpack_from("<ii", d, 18)
        bpp = struct.unpack_from("<H", d, 28)[0]
        print("   BMP: off=%d w=%d h=%d bpp=%d datasize=%d" % (off,w,h,bpp,len(d)-off))
        img = Image.frombytes("RGB",(abs(w),abs(h)), d[off:off+abs(w)*abs(h)*3], "raw","BGR")
        if h>0: img = img.transpose(Image.FLIP_TOP_BOTTOM)
        out = os.path.join(base, name.replace(".png","_conv.png"))
        img.save(out)
        print("   saved", out)