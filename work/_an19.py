import zipfile, io, hashlib

A = r"E:\A CODING\LoliCVi\work\harmony_8001793430496591\_repro_fspatch.amr"
B = r"C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr"
za, zb = zipfile.ZipFile(A), zipfile.ZipFile(B)
print("names equal:", za.namelist() == zb.namelist())
for ia, ib in zip(za.infolist(), zb.infolist()):
    ca, cb = za.read(ia.filename), zb.read(ib.filename)
    print("  %-26s content=%s  dt a=%s b=%s  crc %08x/%08x  extattr %08x/%08x  comp %d/%d" % (
        ia.filename, "SAME" if ca == cb else "DIFF",
        ia.date_time, ib.date_time, ia.CRC, ib.CRC,
        ia.external_attr, ib.external_attr, ia.compress_size, ib.compress_size))
