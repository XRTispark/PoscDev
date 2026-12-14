import re, os

OUT = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591"
new = open(os.path.join(OUT, "app.js.bin"), "rb").read()
old = open(r"E:\A CODING\LoliCVi\work\device_randomimage\app.js.bin", "rb").read()


def runs(b, minlen=5):
    return [x for x in re.findall(rb"[\x20-\x7e\t]{%d,}" % minlen, b)]


rn, ro = runs(new), runs(old)
print("new runs", len(rn), "old runs", len(ro))

sn = [x for x in rn]
so = [x for x in ro]

# set diff on exact strings
setn = set(rn)
seto = set(ro)
print("\n=== strings ONLY in new (%d) ===" % len(setn - seto))
for x in sorted(setn - seto)[:80]:
    print("  +", x[:120].decode("utf-8", "replace"))

print("\n=== strings ONLY in old (%d) ===" % len(seto - setn))
for x in sorted(seto - setn)[:80]:
    print("  -", x[:120].decode("utf-8", "replace"))
