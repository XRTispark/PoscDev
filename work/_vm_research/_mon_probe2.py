import socket, time, os

s = socket.create_connection(("127.0.0.1", 4445), timeout=10)
s.settimeout(10)
time.sleep(0.3)
try:
    s.recv(65536)
except OSError:
    pass

def read_all(t=2.0):
    buf = b''
    end = time.time() + t
    while time.time() < end:
        try:
            s.settimeout(0.4)
            d = s.recv(65536)
            if not d: break
            buf += d
        except OSError:
            pass
    return buf.decode('utf-8', 'replace')

# use a no-space absolute path with forward slashes
dest = 'E:/ACODING/scr.ppm'
for cmd in ["info status", "screendump " + dest, "info version"]:
    s.sendall((cmd + "\n").encode())
    time.sleep(0.5)
    out = read_all(2.5)
    # strip ANSI echo noise: keep last 400 chars
    print("CMD:", cmd)
    print("RESP tail:", repr(out[-500:]))
    print('---')
s.close()
print("file exists:", os.path.exists(dest))
if os.path.exists(dest):
    print("size:", os.path.getsize(dest))
