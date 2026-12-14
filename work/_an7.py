import re, os, collections

OUT = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591"
b = open(os.path.join(OUT, "app.js.bin"), "rb").read()

# ASCII runs (longer, to catch full URLs / strings)
asc = [x.decode("utf-8", "replace") for x in re.findall(rb"[\x20-\x7e\t]{4,}", b)]
# UTF-16LE runs
u16 = []
for m in re.finditer(rb"(?:[\x20-\x7e]\x00){4,}", b):
    u16.append(m.group().decode("utf-16-le", "replace"))

print("ascii runs:", len(asc), " utf16 runs:", len(u16))
allstr = asc + u16
print("total:", len(allstr))

# URL-like
print("\n=== URLs / endpoints ===")
seen = set()
for s in allstr:
    for u in re.findall(r"https?://[^\s'\"<>)]+", s):
        if u not in seen:
            seen.add(u)
            print("  ", u)

print("\n=== shell / system commands ===")
kw = ["curl", "ffmpeg", "sh ", ".sh", "runShell", "exec", "chmod", "wget", "busybox", "awk", "sed", "mktemp", "dd "]
for s in allstr:
    if any(k in s for k in kw) and len(s) < 400:
        print("  ", s[:300])
