"""Grab the running VM's framebuffer via QEMU HMP screendump and convert PPM->PNG.

The framework's dpctl screenshot() passes an unquoted path containing spaces
(E:\\A CODING\\...) to `screendump`, which QEMU's HMP parser splits at the space.
Workaround for evidence capture: use a no-space temp path, then encode PNG here.
"""
import socket, time, os, re, zlib, struct

MON = ("127.0.0.1", 4445)
PPM = "E:/ACODING/s6pro.ppm"
PNG = r"E:\A CODING\LoliCVi\work\_vm_research\smoke_s6pro.png"
SPACEY = "E:/A CODING/LoliCVi/work/_vm_research/space_test.ppm"

def monitor(cmds):
    s = socket.create_connection(MON, timeout=10)
    s.settimeout(10)
    time.sleep(0.3)
    try: s.recv(65536)
    except OSError: pass
    for c in cmds:
        s.sendall((c + "\n").encode())
        time.sleep(1.0)
        try: s.recv(65536)
        except OSError: pass
    s.close()

# --- hypothesis test: does quoting the space-containing path help? ---
for p in (SPACEY, '"' + SPACEY + '"', PPM):
    if os.path.exists(SPACEY): os.remove(SPACEY)
    if os.path.exists(PPM): os.remove(PPM)
    monitor(["screendump " + p])
    print("cmd: screendump", p)
    print("   space_test.ppm:", os.path.exists(SPACEY),
          "s6pro.ppm:", os.path.exists(PPM),
          "size:", os.path.getsize(PPM) if os.path.exists(PPM) else 0)

# --- final grab to the no-space path ---
if not os.path.exists(PPM):
    monitor(["screendump " + PPM])

raw = open(PPM, "rb").read()
print("ppm bytes:", len(raw))

# robust P6 PPM parser (QEMU emits a '# ...' comment line)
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
print("PPM:", magic, w, "x", h, "max=", maxv)
pix = raw[pos:pos + w*h*3]
print("pixel bytes:", len(pix))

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
