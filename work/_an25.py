P = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591\app.js.bin"
d = open(P, "rb").read()
print("around 0x1e0:", d[0x1e0:0x260].hex())
print()
print("ascii:", d[0x1e0:0x260])
print()
# 已知 atom[109] 应是 "随机 Pixiv 插画（含作品信息）" 18 码元
target = "随机 Pixiv 插画（含作品信息）".encode("utf-16-le")
print("target len(bytes):", len(target))
print("found at:", hex(d.find(target)) if d.find(target) >= 0 else "NOT FOUND")
i = d.find(target)
if i >= 0:
    print("preceding 12 bytes:", d[i-12:i].hex())
    print("atom bytes:", d[i:i+len(target)].decode("utf-16-le"))
