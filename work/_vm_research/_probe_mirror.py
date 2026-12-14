import urllib.request, time, concurrent.futures, sys

BIG = "lbdl0030/dictpen-rootfs/releases/download/S6pro/S6-1-pro-ro-system_b.img"
MIRRORS = {
    "ghfast": "https://ghfast.top/https://github.com/" + BIG,
    "ghproxy": "https://gh-proxy.com/https://github.com/" + BIG,
    "direct": "https://github.com/" + BIG,
}

def one(mirror, url, start, mb):
    n = mb << 20
    req = urllib.request.Request(url, headers={
        "User-Agent": "dictpen-vm/1.0",
        "Range": f"bytes={start}-{start + n - 1}"})
    t = time.time()
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            status = getattr(r, "status", 200)
            cr = r.headers.get("Content-Range", "")
            got = 0
            while time.time() - t < 60:
                b = r.read(1 << 20)
                if not b:
                    break
                got += len(b)
        dt = time.time() - t
        return f"{mirror} start={start>>20}MB want={mb}MB status={status} cr={cr!r} got={got>>20}MB dt={dt:.1f}s {got/1048576/max(dt,.01):.2f}MB/s"
    except Exception as e:
        return f"{mirror} start={start>>20}MB ERR {type(e).__name__}: {str(e)[:120]} dt={time.time()-t:.1f}s"

# single 16MB range on big file, each mirror
for m, u in MIRRORS.items():
    print(one(m, u, 0, 16), flush=True)

# 4 parallel 16MB ranges on ghfast to gauge aggregate
print("--- 4x parallel 16MB on ghfast ---", flush=True)
t = time.time()
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    futs = [ex.submit(one, "ghfast", MIRRORS["ghfast"], i * 64 << 20, 16) for i in range(4)]
    for f in concurrent.futures.as_completed(futs):
        print(f.result(), flush=True)
print(f"aggregate wall {time.time()-t:.1f}s", flush=True)
