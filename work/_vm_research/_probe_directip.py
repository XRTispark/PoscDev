import socket, urllib.request, time, ssl

REAL = {
    "github.com": "20.205.243.166",
    "release-assets.githubusercontent.com": "185.199.109.133",
    "objects.githubusercontent.com": "185.199.109.133",
}
_orig = socket.getaddrinfo
def patched(host, port, *a, **k):
    if host in REAL and port == 443:
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (REAL[host], port))]
    return _orig(host, port, *a, **k)
socket.getaddrinfo = patched

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def probe(url, mb, timeout=30, label=""):
    n = mb << 20
    req = urllib.request.Request(url, headers={"User-Agent": "dictpen-vm/1.0", "Range": f"bytes=0-{n-1}"})
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            cert = r.fp.raw._sock.getpeercert(binary_form=False) if hasattr(r.fp, "raw") else None
            got = 0
            while time.time() - t < timeout:
                b = r.read(1 << 20)
                if not b: break
                got += len(b)
        dt = time.time()-t
        print(f"{label} OK status={getattr(r,'status',200)} cr={r.headers.get('Content-Range','')!r} got={got>>20}MB dt={dt:.1f}s {got/1048576/max(dt,.01):.2f}MB/s final={r.geturl()[:120]}", flush=True)
    except Exception as e:
        print(f"{label} ERR {type(e).__name__}: {str(e)[:200]} dt={time.time()-t:.1f}s", flush=True)

# dump cert via raw socket
try:
    s = ctx.wrap_socket(socket.create_connection(("20.205.243.166", 443), 8), server_hostname="github.com")
    print("cert issuer/subject:", s.getpeercert(), flush=True)
    s.close()
except Exception as e:
    print("cert dump ERR", e, flush=True)

url = "https://github.com/lbdl0030/dictpen-rootfs/releases/download/S6pro/S6-1-pro-ro-system_b.img"
probe(url, 4, 25, "unverified")
