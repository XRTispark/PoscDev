import socket, time

s = socket.create_connection(("127.0.0.1", 4445), timeout=10)
s.settimeout(10)
time.sleep(0.3)
try:
    print("GREETING:", s.recv(65536).decode('utf-8', 'replace')[:500])
except OSError as e:
    print("greeting recv:", e)

for cmd in ["info status", "info vnc", "screendump E:/A CODING/LoliCVi/work/_vm_research/_probe_screen.ppm"]:
    s.sendall((cmd + "\n").encode())
    time.sleep(0.8)
    try:
        out = s.recv(65536).decode('utf-8', 'replace')
    except OSError as e:
        out = "(recv: %s)" % e
    print("CMD:", cmd)
    print("RESP:", repr(out[:800]))
s.close()
