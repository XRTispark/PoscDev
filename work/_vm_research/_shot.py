"""Usage: _shot.py <png-out>  — grab framebuffer via QEMU HMP screendump (no-space temp path)."""
import socket, time, os, zlib, struct, sys

MON = ("127.0.0.1", 4445)
PPM = "E:/ACODING/_shot.ppm"          # no spaces: QEMU HMP splits unquoted args
PNG = sys.argv[1]

def hmp(cmd):
    s = socket.create_connection(MON, timeout=10)
    s.settimeout(10)
    time.sleep(0.25)
    try: s.recv(65536)
    except OSError: pass
    s.sendall((cmd + "\n").encode())
    time.sleep(1.0)
    try: s.recv(65536)
    except OSError: pass
    s.close()

if os.path.exists(PPM): os.remove(PPM)
hmp("screendump " + PPM)
raw = open(PPM, "rb").read()
pos, parts = 0, []
while len(parts) < 4:
    while raw[pos:pos+1].isspace(): pos += 1
    if raw[pos:pos+1] == b"#":
        while raw[pos:pos+1] not in (b"\n", b""): pos += 1
        continue
    st = pos
    while not raw[pos:pos+1].isspace(): pos += 1
    parts.append(raw[st:pos])
pos += 1
magic, w, h, maxv = parts[0].decode(), int(parts[1]), int(parts[2]), int(parts[3])
pix = raw[pos:pos + w*h*3]
print("PPM:", magic, w, "x", h, "bytes", len(raw))

def chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))

scan = b"".join(b"\x00" + pix[y*w*3:(y+1)*w*3] for y in range(h))
png = (b"\x89PNG\r\n\x1a\n"
       + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
       + chunk(b"IDAT", zlib.compress(scan, 9))
       + chunk(b"IEND", b""))
open(PNG, "wb").write(png)
print("wrote", PNG, os.path.getsize(PNG), "bytes")
