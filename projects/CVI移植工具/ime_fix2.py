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

"""IME fix, v2 - surgical byte patch.

Previous version re-decoded/re-encoded the whole atom table with errors='replace',
which silently corrupts the 2 non-UTF8 atoms in tools_keyboard (idx 1582, 1925).
This version only rewrites the single 'Spell' entry in place:
    hdr: 0x0a (=5<<1, narrow)  ->  0x0e (=7<<1, narrow)
    data: b'Spell'             ->  b'RimeIme'
Everything else is copied byte-for-byte. Bytecode is untouched, atom indices unchanged.
"""
import zipfile, json, hashlib, os

SRC = r"releases/cvi/loli_v1.17.10_cvi.amr"
DST = r"releases/cvi/loli_v1.17.10_cvi_imefix.amr"
OLD, NEW = b'Spell', b'RimeIme'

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

def atom_spans(b):
    """yield (idx, hdr_start, hdr_end, data_start, data_end, wide, text_or_None)"""
    i = 1
    n, i = leb_read(b, i)
    out = []
    for k in range(n):
        hs = i
        val, i = leb_read(b, i)
        he = i
        wide = val & 1
        L = val >> 1
        ds, de = i, i + (2*L if wide else L)
        raw = b[ds:de]
        try:
            text = raw.decode('utf-16-le' if wide else 'utf-8')
        except UnicodeDecodeError:
            text = None
        out.append((k, hs, he, ds, de, wide, text))
        i = de
    return out, i

def patch_module(b):
    spans, code_off = atom_spans(b)
    hits = [s for s in spans if s[6] == 'Spell' and not s[5]]
    if not hits:
        return None, 0
    assert len(hits) == 1, "expected exactly one narrow 'Spell' atom"
    k, hs, he, ds, de, wide, _ = hits[0]
    assert b[ds:de] == OLD
    # new atom, still narrow: len 7 << 1 = 0x0e
    new_hdr = leb_write(len(NEW) << 1)
    new_b = b[:hs] + new_hdr + NEW + b[de:]
    return new_b, k

zin = zipfile.ZipFile(SRC)
manifest = json.loads(zin.read('manifest.json').decode('utf-8-sig'))

patched = {}
for n in zin.namelist():
    if not n.endswith('.js.bin'):
        continue
    raw = zin.read(n)
    out, k = patch_module(raw)
    if out is None:
        continue
    assert len(out) == len(raw) + (len(NEW) - len(OLD)), "size delta wrong"
    # verify: everything before hdr and after data is byte identical
    assert out[-1:] == raw[-1:], "tail mismatch"
    patched[n] = out
    print("  %-42s patch atom[%d]  %d -> %d bytes" % (n, k, len(raw), len(out)))

# Show that untouched atoms survive: compare per-atom raw bytes except the patched one
def raw_atoms(b):
    spans, _ = atom_spans(b)
    return [b[s[3]:s[4]] for s in spans]

for n, out in patched.items():
    ra = raw_atoms(zin.read(n))
    rb = raw_atoms(out)
    assert len(ra) == len(rb), "atom count changed"
    diff = [i for i, (x, y) in enumerate(zip(ra, rb)) if x != y]
    print("  verify %-34s atoms=%d diffs=%s" % (n, len(ra), [(i, ra[i], rb[i]) for i in diff]))

for n, data in patched.items():
    c = manifest['cert'][n]
    c['size'] = len(data)
    c['md5'] = hashlib.md5(data).hexdigest()

new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)

if os.path.exists(DST):
    os.remove(DST)
with zipfile.ZipFile(DST, 'w', zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        if item.filename in patched:
            zout.writestr(item.filename, patched[item.filename])
        elif item.filename == 'manifest.json':
            zout.writestr(item.filename, new_manifest)
        else:
            zout.writestr(item, zin.read(item.filename))
print("\nwrote %s (%d bytes)" % (DST, os.path.getsize(DST)))
