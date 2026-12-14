import hashlib, os, re, collections

OUT = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591"
new = os.path.join(OUT, "app.js.bin")
old = r"E:\A CODING\LoliCVi\work\device_randomimage\app.js.bin"

nb = open(new, "rb").read()
ob = open(old, "rb").read()
print("new len", len(nb), "md5", hashlib.md5(nb).hexdigest())
print("old len", len(ob), "md5", hashlib.md5(ob).hexdigest())
print("identical:", nb == ob)

# first differing byte
if nb != ob:
    n = min(len(nb), len(ob))
    d = next((i for i in range(n) if nb[i] != ob[i]), n)
    print("first diff at", d, "of", n)
    print(" new:", nb[max(0,d-24):d+40].hex())
    print(" old:", ob[max(0,d-24):d+40].hex())

print("\ntag new:", nb[0], " old:", ob[0])
print("header new:", nb[:16].hex())
print("header old:", ob[:16].hex())


def atoms(b, off=1, limit=60):
    out = []
    i = off
    n = len(b)
    while i + 1 < n and len(out) < limit:
        size = (b[i] << 8) | b[i + 1]
        atom = b[i + 2:i + 2 + size]
        out.append((i, size, atom))
        i += 2 + size
    return out


print("\n--- quickjs atoms (new) ---")
for off, size, a in atoms(nb)[:8]:
    print(" off=%-8d size=%-6d %r" % (off, size, a[:60]))

print("\n--- new: printable string runs (len>=6) ---")
s = re.findall(rb"[\x20-\x7e]{6,}", nb)
print("count", len(s))
for x in s[:25]:
    print("  ", x[:100])
