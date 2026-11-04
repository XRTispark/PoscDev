# -*- coding: utf-8 -*-

# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

"""Build the JS-level variant (Spell->RimeIme in .js.bin atoms) as an A/B comparison.
Uses byte-exact patching (no lossy re-encode)."""
import zipfile, json, hashlib, os

SRC = r"releases/cvi/loli_v1.17.10_cvi.amr"
DST = r"releases/cvi/loli_v1.17.10_cvi_imefix_js.amr"

def leb_read(b, i):
    v = 0; sh = 0
    while True:
        c = b[i]; i += 1
        v |= (c & 0x7f) << sh
        if not (c & 0x80): return v, i
        sh += 7

def leb_write(v):
    out = bytearray()
    while True:
        c = v & 0x7f; v >>= 7
        if v: out.append(c | 0x80)
        else: out.append(c); return bytes(out)

def atom_offsets(b):
    """return list of (header_start, header_end, data_start, data_end, wide, text)"""
    i = 1
    n, i = leb_read(b, i)
    out = []
    for _ in range(n):
        hs = i
        val, i = leb_read(b, i)
        he = i
        wide = val & 1
        L = val >> 1
        ds, de = i, i + (2*L if wide else L)
        raw = b[ds:de]
        try:
            t = raw.decode('utf-16-le' if wide else 'utf-8')
        except UnicodeDecodeError:
            t = None
        out.append((hs, he, ds, de, wide, t))
        i = de
    return out

def patch(b):
    for hs, he, ds, de, wide, t in atom_offsets(b):
        if t == 'Spell' and not wide:
            assert b[ds:de] == b'Spell'
            return b[:hs] + leb_write(7 << 1) + b'RimeIme' + b[de:]
    return b

zin = zipfile.ZipFile(SRC)
manifest = json.loads(zin.read('manifest.json').decode('utf-8-sig'))
payload, order = {}, []
for it in zin.infolist():
    payload[it.filename] = zin.read(it.filename)
    order.append(it)

changed = {}
for n in payload:
    if n.endswith('.js.bin'):
        o = patch(payload[n])
        if o != payload[n]:
            changed[n] = o
            print("  %-30s %d -> %d" % (n, len(payload[n]), len(o)))

for n, d in changed.items():
    manifest['cert'][n] = {'size': len(d), 'md5': hashlib.md5(d).hexdigest()}
nm = json.dumps(manifest, indent=2, ensure_ascii=False)

if os.path.exists(DST):
    os.remove(DST)
with zipfile.ZipFile(DST, 'w', zipfile.ZIP_DEFLATED) as zo:
    for it in order:
        f = it.filename
        if f in changed:
            zo.writestr(f, changed[f])
        elif f == 'manifest.json':
            zo.writestr(f, nm)
        else:
            zo.writestr(f, payload[f])
print("wrote %s (%d bytes)" % (DST, os.path.getsize(DST)))

zf = zipfile.ZipFile(DST)
m = json.loads(zf.read('manifest.json').decode('utf-8-sig'))
bad = [k for k, c in m['cert'].items()
       if k not in zf.namelist() or len(zf.read(k)) != c['size']
       or hashlib.md5(zf.read(k)).hexdigest() != c['md5']]
print("cert bad:", bad, " CRC:", zf.testzip())
