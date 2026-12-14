"""Verify the exact quoting fix needed for dpctl.screendump() on Windows paths."""
import socket, time, os

MON = ("127.0.0.1", 4445)

def hmp(cmd):
    s = socket.create_connection(MON, timeout=10)
    s.settimeout(10)
    time.sleep(0.25)
    try: s.recv(65536)
    except OSError: pass
    s.sendall((cmd + "\n").encode())
    time.sleep(1.2)
    try: s.recv(65536)
    except OSError: pass
    s.close()

cases = [
    # (label, quoted?, path style)
    ("unquoted backslash", r'E:\ACODING\bs.ppm'),
    ("quoted backslash",   '"' + r'E:\ACODING\bsq.ppm' + '"'),
    ("quoted backslash WITH space", '"' + r'E:\A CODING\LoliCVi\work\_vm_research\_qspace.ppm' + '"'),
    ("quoted forward WITH space",  '"' + r'E:/A CODING/LoliCVi/work/_vm_research/_qspace2.ppm' + '"'),
]
for label, arg in cases:
    # clean possible targets
    for p in (r'E:\ACODING\bs.ppm', r'E:\ACODING\bsq.ppm',
              r'E:\A CODING\LoliCVi\work\_vm_research\_qspace.ppm',
              r'E:\A CODING\LoliCVi\work\_vm_research\_qspace2.ppm'):
        if os.path.exists(p): os.remove(p)
    hmp("screendump " + arg)
    results = []
    for p in (r'E:\ACODING\bs.ppm', r'E:\ACODING\bsq.ppm',
              r'E:\A CODING\LoliCVi\work\_vm_research\_qspace.ppm',
              r'E:\A CODING\LoliCVi\work\_vm_research\_qspace2.ppm'):
        if os.path.exists(p): results.append((p, os.path.getsize(p)))
    print(label, "->", results)
