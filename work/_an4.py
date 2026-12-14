import os

OUT = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591"
new = open(os.path.join(OUT, "app.js.bin"), "rb").read()
old = open(r"E:\A CODING\LoliCVi\work\device_randomimage\app.js.bin", "rb").read()

n = len(new)
diffs = [i for i in range(n) if new[i] != old[i]]
print("total differing bytes:", len(diffs), "of", n)
print("first:", diffs[:20])
print("last:", diffs[-20:])

# group into contiguous runs
runs = []
start = prev = diffs[0]
for i in diffs[1:]:
    if i - prev <= 4:
        prev = i
    else:
        runs.append((start, prev))
        start = prev = i
runs.append((start, prev))
print("\n%d diff runs" % len(runs))
for a, b in runs[:40]:
    print("  [%6d..%6d] len=%4d  new=%s  old=%s" % (
        a, b, b - a + 1, new[a:b + 1].hex()[:60], old[a:b + 1].hex()[:60]))
