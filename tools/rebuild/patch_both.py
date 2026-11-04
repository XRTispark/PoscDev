
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

"""
Patch both loli v1.12.103 and v1.12.113 for CVI (S6P) platform.
- v1.12.113: Binary patch (valid ZIP, same .so as v1.12.106)
- v1.12.103: Rebuild from extracted files (original ZIP truncated)
"""
import zipfile
import zlib
import hashlib
import json
import struct
import io
import os

def md5(data):
    return hashlib.md5(data).hexdigest()

# CVI .so (from already-patched v1.12.106)
CVI_SOURCE = r"releases/cvi/loli_cvi_v1.12.106.amr"
with zipfile.ZipFile(CVI_SOURCE, 'r') as z:
    so_data = z.read("libs/libjsapi_bridge.so")
so_md5 = md5(so_data)
so_size = len(so_data)
print(f"CVI .so: {so_size} bytes, md5={so_md5}\n")

# ============================================================
# v1.12.113: Binary patch (same approach as v1.12.106)
# ============================================================
print("=" * 60)
print("v1.12.113: Binary patch")
print("=" * 60)

SRC_113 = r"releases/x7p/loli_v1.12.113.amr"
OUT_113 = r"releases/cvi/loli_cvi_v1.12.113.amr"

# Read original manifest
with zipfile.ZipFile(SRC_113, 'r') as z:
    orig_mfst_bytes = z.read("manifest.json")

orig_text = orig_mfst_bytes.decode('utf-8')
old_str = '"size": 2150456,\n      "md5": "83640b1d1ae3122f534040e17cf49907"'
new_str = f'"size": {so_size},\n      "md5": "{so_md5}"'
assert old_str in orig_text, "Pattern not found in v1.12.113 manifest!"
new_mfst = orig_text.replace(old_str, new_str).encode('utf-8')
print(f"  Manifest: {len(orig_mfst_bytes)} -> {len(new_mfst)} bytes (same: {len(orig_mfst_bytes) == len(new_mfst)})")

# Read original .amr as raw bytes
with open(SRC_113, 'rb') as f:
    orig = f.read()
print(f"  Original: {len(orig)} bytes")

# Parse EOCD
eocd_pos = orig.rfind(b'PK\x05\x06')
cd_size = struct.unpack_from('<I', orig, eocd_pos + 12)[0]
cd_offset = struct.unpack_from('<I', orig, eocd_pos + 16)[0]
num_entries = struct.unpack_from('<H', orig, eocd_pos + 10)[0]
print(f"  Entries: {num_entries}")

# Parse central directory
cd_pos = cd_offset
cd_entries = []
for i in range(num_entries):
    sig = struct.unpack_from('<I', orig, cd_pos)[0]
    assert sig == 0x02014b50
    entry = {
        'ver_made': struct.unpack_from('<H', orig, cd_pos + 4)[0],
        'ver_need': struct.unpack_from('<H', orig, cd_pos + 6)[0],
        'flags': struct.unpack_from('<H', orig, cd_pos + 8)[0],
        'comp_method': struct.unpack_from('<H', orig, cd_pos + 10)[0],
        'mod_time': struct.unpack_from('<H', orig, cd_pos + 12)[0],
        'mod_date': struct.unpack_from('<H', orig, cd_pos + 14)[0],
        'crc32': struct.unpack_from('<I', orig, cd_pos + 16)[0],
        'comp_size': struct.unpack_from('<I', orig, cd_pos + 20)[0],
        'uncomp_size': struct.unpack_from('<I', orig, cd_pos + 24)[0],
        'name_len': struct.unpack_from('<H', orig, cd_pos + 28)[0],
        'extra_len': struct.unpack_from('<H', orig, cd_pos + 30)[0],
        'comment_len': struct.unpack_from('<H', orig, cd_pos + 32)[0],
        'disk_start': struct.unpack_from('<H', orig, cd_pos + 34)[0],
        'int_attr': struct.unpack_from('<H', orig, cd_pos + 36)[0],
        'ext_attr': struct.unpack_from('<I', orig, cd_pos + 38)[0],
        'local_offset': struct.unpack_from('<I', orig, cd_pos + 42)[0],
        'cd_pos': cd_pos,
        'name': orig[cd_pos + 46:cd_pos + 46 + struct.unpack_from('<H', orig, cd_pos + 28)[0]].decode('utf-8'),
    }
    cd_pos += 46 + entry['name_len'] + entry['extra_len'] + entry['comment_len']
    cd_entries.append(entry)

# Parse local file headers
for entry in cd_entries:
    lo = entry['local_offset']
    entry['lfh_name_len'] = struct.unpack_from('<H', orig, lo + 26)[0]
    entry['lfh_extra_len'] = struct.unpack_from('<H', orig, lo + 28)[0]
    entry['data_offset'] = lo + 30 + entry['lfh_name_len'] + entry['lfh_extra_len']

# Build new ZIP
out = io.BytesIO()
new_local_offsets = []

for entry in cd_entries:
    new_local_offsets.append(out.tell())
    name = entry['name']
    lo = entry['local_offset']
    lfh_header = bytearray(orig[lo:lo + 30 + entry['lfh_name_len'] + entry['lfh_extra_len']])

    if name == "libs/libjsapi_bridge.so":
        comp_obj = zlib.compressobj(6, zlib.DEFLATED, -15)
        new_comp = comp_obj.compress(so_data) + comp_obj.flush()
        new_crc = zlib.crc32(so_data) & 0xffffffff
        new_comp_size = len(new_comp)
        new_uncomp_size = so_size
        raw_data = new_comp
        print(f"  REPLACED: {name}")
    elif name == "manifest.json":
        comp_obj = zlib.compressobj(6, zlib.DEFLATED, -15)
        new_comp = comp_obj.compress(new_mfst) + comp_obj.flush()
        new_crc = zlib.crc32(new_mfst) & 0xffffffff
        new_comp_size = len(new_comp)
        new_uncomp_size = len(new_mfst)
        raw_data = new_comp
        print(f"  REPLACED: {name}")
    else:
        new_crc = entry['crc32']
        new_comp_size = entry['comp_size']
        new_uncomp_size = entry['uncomp_size']
        raw_data = orig[entry['data_offset']:entry['data_offset'] + entry['comp_size']]

    struct.pack_into('<I', lfh_header, 14, new_crc)
    struct.pack_into('<I', lfh_header, 18, new_comp_size)
    struct.pack_into('<I', lfh_header, 22, new_uncomp_size)
    flags = struct.unpack_from('<H', lfh_header, 6)[0] & ~0x0008
    struct.pack_into('<H', lfh_header, 6, flags)

    out.write(bytes(lfh_header))
    out.write(raw_data)

    entry['new_crc'] = new_crc
    entry['new_comp_size'] = new_comp_size
    entry['new_uncomp_size'] = new_uncomp_size
    entry['new_flags'] = flags

# Write central directory
cd_start = out.tell()
for i, entry in enumerate(cd_entries):
    name_bytes = entry['name'].encode('utf-8')
    orig_cd_pos = entry['cd_pos']
    orig_cd_var = orig[orig_cd_pos + 46:orig_cd_pos + 46 + entry['name_len'] + entry['extra_len'] + entry['comment_len']]

    cd_entry = bytearray(46)
    struct.pack_into('<I', cd_entry, 0, 0x02014b50)
    struct.pack_into('<H', cd_entry, 4, entry['ver_made'])
    struct.pack_into('<H', cd_entry, 6, entry['ver_need'])
    struct.pack_into('<H', cd_entry, 8, entry['new_flags'])
    struct.pack_into('<H', cd_entry, 10, entry['comp_method'])
    struct.pack_into('<H', cd_entry, 12, entry['mod_time'])
    struct.pack_into('<H', cd_entry, 14, entry['mod_date'])
    struct.pack_into('<I', cd_entry, 16, entry['new_crc'])
    struct.pack_into('<I', cd_entry, 20, entry['new_comp_size'])
    struct.pack_into('<I', cd_entry, 24, entry['new_uncomp_size'])
    struct.pack_into('<H', cd_entry, 28, len(name_bytes))
    struct.pack_into('<H', cd_entry, 30, entry['extra_len'])
    struct.pack_into('<H', cd_entry, 32, entry['comment_len'])
    struct.pack_into('<H', cd_entry, 34, entry['disk_start'])
    struct.pack_into('<H', cd_entry, 36, entry['int_attr'])
    struct.pack_into('<I', cd_entry, 38, entry['ext_attr'])
    struct.pack_into('<I', cd_entry, 42, new_local_offsets[i])

    out.write(bytes(cd_entry))
    out.write(name_bytes)
    out.write(orig_cd_var[entry['name_len']:])

cd_end = out.tell()
new_cd_size = cd_end - cd_start

# Write EOCD
eocd = bytearray(22)
struct.pack_into('<I', eocd, 0, 0x06054b50)
struct.pack_into('<H', eocd, 4, 0)
struct.pack_into('<H', eocd, 6, 0)
struct.pack_into('<H', eocd, 8, len(cd_entries))
struct.pack_into('<H', eocd, 10, len(cd_entries))
struct.pack_into('<I', eocd, 12, new_cd_size)
struct.pack_into('<I', eocd, 16, cd_start)
struct.pack_into('<H', eocd, 20, 0)
out.write(bytes(eocd))

out_data = out.getvalue()
with open(OUT_113, 'wb') as f:
    f.write(out_data)
print(f"  Output: {len(out_data)} bytes ({len(out_data)/1024/1024:.2f} MB)")

# Verify v1.12.113
with zipfile.ZipFile(OUT_113, 'r') as z:
    so_v = z.read("libs/libjsapi_bridge.so")
    mfst = json.loads(z.read("manifest.json"))
    so_e = mfst["cert"]["libs/libjsapi_bridge.so"]
    ok = fail = 0
    for info in z.infolist():
        if info.filename == "manifest.json": continue
        d = z.read(info.filename)
        e = mfst["cert"].get(info.filename)
        if e:
            if md5(d) == e["md5"] and len(d) == e["size"]: ok += 1
            else: fail += 1; print(f"    FAIL: {info.filename}")
    elf_machine = int.from_bytes(so_v[18:20], 'little')
    print(f"  Verify: ARM32={'Y' if elf_machine==40 else 'N'}, so_md5={'Y' if md5(so_v)==so_md5 else 'N'}, "
          f"manifest={'Y' if so_e['md5']==so_md5 else 'N'}, checksums={ok}/{ok+fail}")

# ============================================================
# v1.12.103: Rebuild from extracted files
# ============================================================
print()
print("=" * 60)
print("v1.12.103: Rebuild from extracted files")
print("=" * 60)

SRC_103_DIR = r"test_103"
OUT_103 = r"releases/cvi/loli_cvi_v1.12.103.amr"

# Read manifest
with open(os.path.join(SRC_103_DIR, "manifest.json"), 'r', encoding='utf-8') as f:
    mfst = json.load(f)

# Update .so entry in manifest
old_so_size = mfst["cert"]["libs/libjsapi_bridge.so"]["size"]
mfst["cert"]["libs/libjsapi_bridge.so"]["size"] = so_size
mfst["cert"]["libs/libjsapi_bridge.so"]["md5"] = so_md5
print(f"  .so: {old_so_size} -> {so_size} bytes")

# Check for corrupted RIME zip
rime_zip_key = "rime/packages/wanxiang-pure-17.2.5+loli.1.zip"
rime_zip_path = os.path.join(SRC_103_DIR, "rime", "packages", "wanxiang-pure-17.2.5+loli.1.zip")
rime_zip_size = os.path.getsize(rime_zip_path)
expected_rime_size = mfst["cert"][rime_zip_key]["size"]
print(f"  RIME zip: {rime_zip_size} / {expected_rime_size} bytes (corrupted: {rime_zip_size != expected_rime_size})")

if rime_zip_size != expected_rime_size:
    # Update manifest with actual file size and MD5
    with open(rime_zip_path, 'rb') as f:
        rime_data = f.read()
    rime_md5 = md5(rime_data)
    mfst["cert"][rime_zip_key]["size"] = rime_zip_size
    mfst["cert"][rime_zip_key]["md5"] = rime_md5
    print(f"  RIME zip: updated manifest to actual size={rime_zip_size}, md5={rime_md5}")
    print(f"  WARNING: RIME zip is truncated, input method may not work fully")

# Serialize manifest
new_mfst_bytes = json.dumps(mfst, ensure_ascii=False, indent=2).encode('utf-8')
print(f"  Manifest: {len(new_mfst_bytes)} bytes")

# Collect all files to pack
files_to_pack = []
for root, dirs, files in os.walk(SRC_103_DIR):
    for f in sorted(files):
        fp = os.path.join(root, f)
        rel = fp[len(SRC_103_DIR)+1:].replace('\\', '/')
        files_to_pack.append((rel, fp))

# Also add .so from CVI source
files_to_pack = [(rel, fp) for rel, fp in files_to_pack if rel != "libs/libjsapi_bridge.so" and rel != "manifest.json"]
files_to_pack.append(("libs/libjsapi_bridge.so", None))  # Will use so_data
files_to_pack.append(("manifest.json", None))  # Will use new_mfst_bytes

# Sort to match original order (JS bins first, then images, etc.)
# Read original manifest cert order
cert_order = list(mfst["cert"].keys())
def sort_key(item):
    name = item[0]
    if name in cert_order:
        return cert_order.index(name)
    return len(cert_order)
files_to_pack.sort(key=sort_key)

print(f"  Files to pack: {len(files_to_pack)}")

# Create ZIP
with zipfile.ZipFile(OUT_103, 'w') as zout:
    for rel, fp in files_to_pack:
        if rel == "libs/libjsapi_bridge.so":
            data = so_data
        elif rel == "manifest.json":
            data = new_mfst_bytes
        else:
            with open(fp, 'rb') as f:
                data = f.read()
        zout.writestr(rel, data, compress_type=zipfile.ZIP_DEFLATED)

out_size = os.path.getsize(OUT_103)
print(f"  Output: {out_size} bytes ({out_size/1024/1024:.2f} MB)")

# Verify v1.12.103
with zipfile.ZipFile(OUT_103, 'r') as z:
    entries = z.infolist()
    so_v = z.read("libs/libjsapi_bridge.so")
    mfst = json.loads(z.read("manifest.json"))
    so_e = mfst["cert"]["libs/libjsapi_bridge.so"]
    elf_machine = int.from_bytes(so_v[18:20], 'little')
    ok = fail = 0
    for info in entries:
        if info.filename == "manifest.json": continue
        d = z.read(info.filename)
        e = mfst["cert"].get(info.filename)
        if e:
            if md5(d) == e["md5"] and len(d) == e["size"]: ok += 1
            else: fail += 1; print(f"    FAIL: {info.filename}")
    print(f"  Verify: ARM32={'Y' if elf_machine==40 else 'N'}, so_md5={'Y' if md5(so_v)==so_md5 else 'N'}, "
          f"manifest={'Y' if so_e['md5']==so_md5 else 'N'}, checksums={ok}/{ok+fail}")
    print(f"  appid: {mfst['appid']}, version: {mfst['version']}")

print("\nDone!")
