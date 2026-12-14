import urllib.request, os, time, sys
print("proxy env:", {k: v for k, v in os.environ.items() if "proxy" in k.lower()})
url = "https://github.com/lbdl0030/dictpen-rootfs/releases/download/S6pro/S6-1-pro-ro-system_b.img"
for mb in (1, 4, 16):
    n = mb << 20
    req = urllib.request.Request(url, headers={
        "User-Agent": "dictpen-vm/1.0",
        "Range": f"bytes=0-{n - 1}"})
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            status = getattr(r, "status", 200)
            cr = r.headers.get("Content-Range", "")
            got = 0
            while True:
                b = r.read(1 << 20)
                if not b:
                    break
                got += len(b)
                if time.time() - t > 60:
                    print("  (timeout guard hit)")
                    break
        dt = time.time() - t
        print(f"range {mb}MB: status={status} cr={cr!r} got={got} dt={dt:.1f}s speed={got/1024/1024/max(dt,0.01):.2f} MB/s")
    except Exception as e:
        print(f"range {mb}MB: ERR {type(e).__name__}: {str(e)[:300]} dt={time.time()-t:.1f}s")
    sys.stdout.flush()
