import struct, os

OUT = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591"
new = open(os.path.join(OUT, "app.js.bin"), "rb").read()
old = open(r"E:\A CODING\LoliCVi\work\device_randomimage\app.js.bin", "rb").read()


def read_varint(b, i):
    v = b[i]
    i += 1
    if v & 0x80:
        if v & 0x40:
            v2 = b[i]; i += 1
            v3 = b[i]; i += 1
            v4 = b[i]; i += 1
            v = ((v & 0x3F) << 24) | (v2 << 16) | (v3 << 8) | v4
        else:
            v2 = b[i]; i += 1
            v = ((v & 0x7F) << 8) | v2
    return v, i


def parse_atoms(b):
    """QuickJS bytecode: [0]=version, then atom_count? Actually header is
    magic 'qjsc'? Here tag=1. Layout: u8 tag, u16? Let's brute force:
    try: at position 1, read varint count, then atoms as (len<<1|wide)."""
    i = 1
    # try: first varint = number of atoms? new byte[1]=0xf3 0x06 -> 0x06f3=1779 if (0x7f<<8)|0x06
    cnt, j = read_varint(b, i)
    return cnt, j


cnt_new, pos = parse_atoms(new)
print("varint at 1 =", cnt_new, "next pos", pos, "bytes", new[1:4].hex())

# The format used by qjsc for JS_WriteObject: 
#   u8 tag, u16 atom_count? Let's inspect: 0x01 then f3 06 -> little endian u16 = 0x06f3 = 1779, pos=3
print("as LE u16:", struct.unpack_from("<H", new, 1)[0])
print("byte3..:", new[3:14].hex())

# So likely: tag(1) + atom_count as u16 LE (1779) + atom_table
atom_count = struct.unpack_from("<H", new, 1)[0]
i = 3


def parse_atom_table(b, i, count):
    atoms = []
    for _ in range(count):
        if i >= len(b):
            break
        hdr = b[i]
        i += 1
        n = hdr >> 1
        wide = hdr & 1
        if n == 0:
            continue
        if wide:
            s = b[i:i + n * 2].decode("utf-16-le", "replace")
            i += n * 2
        else:
            s = b[i:i + n].decode("latin-1")
            i += n
        atoms.append(s)
    return atoms, i


atoms_new, end_new = parse_atom_table(new, 3, atom_count)
atoms_old, end_old = parse_atom_table(old, 3, atom_count)
print("parsed atoms new:", len(atoms_new), "end", end_new)
print("parsed atoms old:", len(atoms_old), "end", end_old)
print("first 40 new:", atoms_new[:40])
print("first 40 old:", atoms_old[:40])
print("\ndiff atoms:", [(a, b) for a, b in zip(atoms_new, atoms_old) if a != b])
print("\natom with 'fs':", [a for a in atoms_new if a in ("fs", "ok")])
