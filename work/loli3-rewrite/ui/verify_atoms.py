"""Extract atoms from the rewritten AMR's .js.bin files to confirm the
Chinese UI strings and secret-gate logic actually survived qjsc bytecode
compilation (tag=0x01, UTF-16LE wide atoms)."""
import zipfile, json, os, sys

DEFAULT_AMR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "8001687764241399.3_0_0.amr")
amr = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_AMR


def leb128(d, i):
    n = shift = 0
    while True:
        b = d[i]; i += 1
        n |= (b & 0x7f) << shift
        if not (b & 0x80):
            return n, i
        shift += 7


def atoms(d):
    assert d[0] == 1, "tag != 1"
    cnt, i = leb128(d, 1)
    out = []
    for _ in range(cnt):
        v, i = leb128(d, i)
        wide = v & 1
        nchars = v >> 1
        blen = nchars * 2 if wide else nchars
        raw = d[i:i + blen]; i += blen
        out.append(raw.decode("utf-16-le") if wide else raw.decode("latin-1"))
    return out


z = zipfile.ZipFile(amr)
print("=" * 70)
for name in sorted(n for n in z.namelist() if n.endswith(".js.bin")):
    a = atoms(z.read(name))
    cn = [s for s in a if any("\u4e00" <= c <= "\u9fff" for c in s)]
    print(f"\n{name}: {len(a)} atoms, {len(cn)} contain CJK")
    print("  CJK atoms:", " | ".join(cn[:60]))

# Cross-check the secret-gate / settings strings that must be present
allatoms = []
for name in z.namelist():
    if name.endswith(".js.bin"):
        allatoms += atoms(z.read(name))
joined = "\n".join(allatoms)
keys = ["更改计算器中的解锁口令", "入口口令已更新", "口令需为 1–12 位数字",
        "隐藏桌面并清除当前算式", "回到计算器", "桌面入口", "强调色",
        "月光灰", "暖砂", "淡紫", "动画效果", "桌面方向", "界面字体",
        "Noto Sans", "经典字体", "系统设置", "笔上 QQ", "Loli · 让小屏幕，也有好体验",
        "entrySecret", "desktopEntrySecret", "unlocked"]
print("\n" + "=" * 70)
print("REQUIRED STRING PRESENCE CHECK:")
missing = []
for k in keys:
    hit = k in joined
    print(f"  {'OK ' if hit else 'MISS'}  {k}")
    if not hit:
        missing.append(k)
print("\nMISSING:", missing if missing else "none")
z.close()
