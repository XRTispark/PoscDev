import zipfile, os, sys

DEFAULT_AMR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "8001687764241399.3_0_0.amr")
amr = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_AMR
z = zipfile.ZipFile(amr)
elf = []
total_uncomp = 0
for n in z.namelist():
    d = z.read(n)
    total_uncomp += len(d)
    if d[:4] == b"\x7fELF":
        elf.append((n, len(d), d[4], d[5], int.from_bytes(d[18:20], "little")))
print("total entries:", len(z.namelist()))
print("total uncompressed:", total_uncomp)
print("ELF binaries:", len(elf))
for n, sz, cls, endian, machine in elf:
    print(f"  {n} size={sz} class={cls} machine=0x{machine:x}")
print("\nALL ENTRIES:")
for n in z.namelist():
    d = z.read(n)
    kind = "ELF" if d[:4] == b"\x7fELF" else ("JS.BIN" if n.endswith(".js.bin") else "")
    print(f"  {n:50s} {len(d):8d} {kind}")
z.close()
