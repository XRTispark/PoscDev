import zipfile, json, hashlib, os, re
src = r"E:\A CODING\LoliCVi\releases\x7p\8001687764241362.0_5_64.amr"
dst = r"E:\A CODING\LoliCVi\work\_vm_research\patched.amr"
D = "/userdisk/secondary/miniapp/data/mini_app/pkg/8001687764241362/a/assets/runtime"

# ---- strings scan of framelab glue .so (original 27KB inside amr) ----
z0 = zipfile.ZipFile(src)
so = z0.read("libs/libjsapi_framelab.so")
strs = re.findall(rb"[\x20-\x7e]{4,}", so)
kw = ("direct","pen-owner","LOLI","FRAME","env","getenv","cfg","config","overlay","plane","DRM","fallback","asset","channel","spawn")
hits = sorted({s.decode("latin1") for s in strs if any(k.lower() in s.decode("latin1").lower() for k in kw)})
print("=== framelab .so keyword strings ===")
for h in hits: print("  ", h)

# ---- wrapper: strip --pen-owner <pid>, add --direct, pass everything else through ----
sh = """#!/bin/sh
D=""" + D + """
LOG=/userdisk/loli-frame-lab/wrapper.log
{ echo "=== $(date) argc=$# ==="; i=0; for a in "$@"; do echo "argv[$i]=$a"; i=$((i+1)); done; echo "PWD=$PWD"; } >> "$LOG" 2>&1
NEW=""
skip=0
for a in "$@"; do
  if [ "$skip" = "1" ]; then skip=0; continue; fi
  if [ "$a" = "--pen-owner" ]; then skip=1; continue; fi
  NEW="$NEW $a"
done
exec "$D/loli-frame-lab.real" --direct $NEW
"""
wdata = sh.encode("utf-8")

if os.path.exists(dst): os.remove(dst)
zo = zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED)
for item in z0.infolist():
    data = z0.read(item.filename)
    if item.filename == "manifest.json":
        m = json.loads(data)
        cert = m["cert"]
        cert["assets/runtime/loli-frame-lab"] = {"size": len(wdata), "md5": hashlib.md5(wdata).hexdigest()}
        cert["assets/runtime/loli-frame-lab.real"] = {"size": 4273296, "md5": "ade1f8da82b86497d9e3303b56777584"}
        data = json.dumps(m, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    elif item.filename == "assets/runtime/loli-frame-lab":
        real = zipfile.ZipInfo("assets/runtime/loli-frame-lab.real")
        real.date_time = item.date_time; real.external_attr = item.external_attr; real.create_system = item.create_system
        zo.writestr(real, data)
        data = wdata
    zi = zipfile.ZipInfo(item.filename, date_time=item.date_time)
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.external_attr = item.external_attr; zi.create_system = item.create_system
    zo.writestr(zi, data)
zo.close(); z0.close()

z = zipfile.ZipFile(dst)
print("=== patched.amr ===", os.path.getsize(dst), "bytes,", len(z.namelist()), "entries")
m = json.loads(z.read("manifest.json"))
print("cert entries:", len(m["cert"]))
for n in ("assets/runtime/loli-frame-lab","assets/runtime/loli-frame-lab.real"):
    d = z.read(n); print("  ", n, len(d), hashlib.md5(d).hexdigest(), "exec" if (z.getinfo(n).external_attr>>16)&0o111 else "NOEXEC")
print("testzip:", z.testzip())