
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
Binary-level .amr patcher:
- Reads original releases/x7p/loli_v1.12.106.amr
- Replaces libs/libjsapi_bridge.so with CVI 32-bit version
- Updates manifest.json checksums
- Preserves exact original ZIP structure for all other files
- Writes output as releases/cvi/loli_cvi_v1.12.106.amr
"""
import struct
import zlib
import hashlib
import json
import io
import os
import zipfile

SRC_AMR = r"releases/x7p/loli_v1.12.106.amr"
CVI_AMR = r"cvi.amr"
OUT_AMR = r"releases/cvi/loli_cvi_v1.12.106.amr"

def md5(data):
    return hashlib.md5(data).hexdigest()

# Read CVI .so
with zipfile.ZipFile(CVI_AMR, 'r') as z:
    so_data = z.read("libs/libjsapi_bridge.so")
so_md5 = md5(so_data)
so_size = len(so_data)
print(f"CVI .so: {so_size} bytes, md5={so_md5}")

# Read original manifest, do raw string replacement (size-preserving)
with zipfile.ZipFile(SRC_AMR, 'r') as z:
    orig_mfst_bytes = z.read("manifest.json")

orig_text = orig_mfst_bytes.decode('utf-8')
old_str = '"size": 2150456,\n      "md5": "83640b1d1ae3122f534040e17cf49907"'
new_str = '"size": 2220904,\n      "md5": "e604db5922585c9f8af5fb02c3616735"'
assert len(old_str) == len(new_str), f"Length mismatch!"
assert old_str in orig_text, "Pattern not found!"
new_mfst = orig_text.replace(old_str, new_str).encode('utf-8')
assert len(new_mfst) == len(orig_mfst_bytes), "Manifest size changed!"
print(f"Manifest: {len(orig_mfst_bytes)} -> {len(new_mfst)} bytes (preserved)")

# Read original .amr as raw bytes
with open(SRC_AMR, 'rb') as f:
    orig = f.read()
print(f"\nOriginal .amr: {len(orig)} bytes")

# Find End of Central Directory Record
eocd_pos = orig.rfind(b'PK\x05\x06')
assert eocd_pos >= 0, "No EOCD found"

cd_size = struct.unpack_from('<I', orig, eocd_pos + 12)[0]
cd_offset = struct.unpack_from('<I', orig, eocd_pos + 16)[0]
num_entries = struct.unpack_from('<H', orig, eocd_pos + 10)[0]
print(f"EOCD: entries={num_entries}, cd_offset={cd_offset}, cd_size={cd_size}")

# Parse all central directory entries
cd_pos = cd_offset
cd_entries = []
for i in range(num_entries):
    sig = struct.unpack_from('<I', orig, cd_pos)[0]
    assert sig == 0x02014b50, f"Bad CD sig at {cd_pos}: {sig:#x}"

    ver_made = struct.unpack_from('<H', orig, cd_pos + 4)[0]
    ver_need = struct.unpack_from('<H', orig, cd_pos + 6)[0]
    flags = struct.unpack_from('<H', orig, cd_pos + 8)[0]
    comp_method = struct.unpack_from('<H', orig, cd_pos + 10)[0]
    mod_time = struct.unpack_from('<H', orig, cd_pos + 12)[0]
    mod_date = struct.unpack_from('<H', orig, cd_pos + 14)[0]
    crc32_val = struct.unpack_from('<I', orig, cd_pos + 16)[0]
    comp_size = struct.unpack_from('<I', orig, cd_pos + 20)[0]
    uncomp_size = struct.unpack_from('<I', orig, cd_pos + 24)[0]
    name_len = struct.unpack_from('<H', orig, cd_pos + 28)[0]
    extra_len = struct.unpack_from('<H', orig, cd_pos + 30)[0]
    comment_len = struct.unpack_from('<H', orig, cd_pos + 32)[0]
    disk_start = struct.unpack_from('<H', orig, cd_pos + 34)[0]
    int_attr = struct.unpack_from('<H', orig, cd_pos + 36)[0]
    ext_attr = struct.unpack_from('<I', orig, cd_pos + 38)[0]
    local_offset = struct.unpack_from('<I', orig, cd_pos + 42)[0]
    name = orig[cd_pos + 46:cd_pos + 46 + name_len].decode('utf-8')

    cd_entries.append({
        'name': name, 'ver_made': ver_made, 'ver_need': ver_need,
        'flags': flags, 'comp_method': comp_method,
        'mod_time': mod_time, 'mod_date': mod_date,
        'crc32': crc32_val, 'comp_size': comp_size, 'uncomp_size': uncomp_size,
        'name_len': name_len, 'extra_len': extra_len, 'comment_len': comment_len,
        'disk_start': disk_start, 'int_attr': int_attr, 'ext_attr': ext_attr,
        'local_offset': local_offset, 'cd_pos': cd_pos,
    })
    cd_pos += 46 + name_len + extra_len + comment_len

print(f"Parsed {len(cd_entries)} CD entries")

# Parse local file headers and find data offsets
for entry in cd_entries:
    lo = entry['local_offset']
    sig = struct.unpack_from('<I', orig, lo)[0]
    assert sig == 0x04034b50, f"Bad LFH sig for {entry['name']}: {sig:#x}"

    lfh_name_len = struct.unpack_from('<H', orig, lo + 26)[0]
    lfh_extra_len = struct.unpack_from('<H', orig, lo + 28)[0]
    data_offset = lo + 30 + lfh_name_len + lfh_extra_len

    entry['lfh_name_len'] = lfh_name_len
    entry['lfh_extra_len'] = lfh_extra_len
    entry['data_offset'] = data_offset

    # Check if data descriptor follows (flag bit 3)
    has_dd = bool(entry['flags'] & 0x0008)
    entry['has_data_desc'] = has_dd

# Build the new ZIP
out = io.BytesIO()
new_local_offsets = []

for entry in cd_entries:
    new_local_offsets.append(out.tell())
    name = entry['name']
    lo = entry['local_offset']

    # Read the original local header (30 + name + extra)
    lfh_header = bytearray(orig[lo:lo + 30 + entry['lfh_name_len'] + entry['lfh_extra_len']])

    if name == "libs/libjsapi_bridge.so":
        # Replace .so - use raw DEFLATE (no zlib header/checksum)
        comp_obj = zlib.compressobj(6, zlib.DEFLATED, -15)
        new_comp = comp_obj.compress(so_data) + comp_obj.flush()
        new_crc = zlib.crc32(so_data) & 0xffffffff
        new_comp_size = len(new_comp)
        new_uncomp_size = so_size
        raw_data = new_comp
        print(f"  REPLACED: {name} (uncomp={new_uncomp_size}, comp={new_comp_size})")

    elif name == "manifest.json":
        # Replace manifest - use raw DEFLATE
        comp_obj = zlib.compressobj(6, zlib.DEFLATED, -15)
        new_comp = comp_obj.compress(new_mfst) + comp_obj.flush()
        new_crc = zlib.crc32(new_mfst) & 0xffffffff
        new_comp_size = len(new_comp)
        new_uncomp_size = len(new_mfst)
        raw_data = new_comp
        print(f"  REPLACED: {name} (uncomp={new_uncomp_size}, comp={new_comp_size})")

    else:
        # Copy original compressed data
        new_crc = entry['crc32']
        new_comp_size = entry['comp_size']
        new_uncomp_size = entry['uncomp_size']
        raw_data = orig[entry['data_offset']:entry['data_offset'] + entry['comp_size']]

    # Update CRC, sizes in LFH (offsets 14, 18, 22)
    struct.pack_into('<I', lfh_header, 14, new_crc)
    struct.pack_into('<I', lfh_header, 18, new_comp_size)
    struct.pack_into('<I', lfh_header, 22, new_uncomp_size)

    # Clear data descriptor flag (bit 3) - write sizes directly in header
    flags = struct.unpack_from('<H', lfh_header, 6)[0]
    flags = flags & ~0x0008  # Clear bit 3
    struct.pack_into('<H', lfh_header, 6, flags)

    # Write LFH + data
    out.write(bytes(lfh_header))
    out.write(raw_data)

    # Store new values for CD
    entry['new_crc'] = new_crc
    entry['new_comp_size'] = new_comp_size
    entry['new_uncomp_size'] = new_uncomp_size
    entry['new_flags'] = flags

# Write central directory
cd_start = out.tell()

for i, entry in enumerate(cd_entries):
    name_bytes = entry['name'].encode('utf-8')
    orig_cd_pos = entry['cd_pos']

    # Read original CD entry (variable part: name + extra + comment)
    orig_cd_var = orig[orig_cd_pos + 46:orig_cd_pos + 46 + entry['name_len'] + entry['extra_len'] + entry['comment_len']]

    # Build new CD entry
    cd_entry = bytearray(46)
    struct.pack_into('<I', cd_entry, 0, 0x02014b50)  # signature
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
    # Write original extra + comment
    out.write(orig_cd_var[entry['name_len']:])

cd_end = out.tell()
new_cd_size = cd_end - cd_start

# Write EOCD
eocd = bytearray(22)
struct.pack_into('<I', eocd, 0, 0x06054b50)
struct.pack_into('<H', eocd, 4, 0)  # disk number
struct.pack_into('<H', eocd, 6, 0)  # disk with CD
struct.pack_into('<H', eocd, 8, len(cd_entries))
struct.pack_into('<H', eocd, 10, len(cd_entries))
struct.pack_into('<I', eocd, 12, new_cd_size)
struct.pack_into('<I', eocd, 16, cd_start)
struct.pack_into('<H', eocd, 20, 0)  # comment length
out.write(bytes(eocd))

# Write output
out_data = out.getvalue()
with open(OUT_AMR, 'wb') as f:
    f.write(out_data)

print(f"\nOutput: {OUT_AMR}")
print(f"Size: {len(out_data)} bytes ({len(out_data)/1024/1024:.2f} MB)")
print(f"Original: {len(orig)} bytes ({len(orig)/1024/1024:.2f} MB)")

# Verify
print(f"\n=== Verification ===")
with zipfile.ZipFile(OUT_AMR, 'r') as z:
    entries = z.infolist()
    print(f"Entries: {len(entries)}")

    # Check .so
    so_v = z.read("libs/libjsapi_bridge.so")
    print(f"\n.so: size={len(so_v)}, md5={md5(so_v)}")
    print(f"  Expected: size={so_size}, md5={so_md5}")
    print(f"  Match: {len(so_v) == so_size and md5(so_v) == so_md5}")

    # Check ELF
    print(f"  ELF class: {so_v[4]} ({'32-bit ARM' if so_v[4]==1 else '64-bit'})")
    machine = int.from_bytes(so_v[18:20], 'little')
    print(f"  ELF machine: {machine} ({'ARM' if machine==40 else 'AArch64' if machine==183 else 'unknown'})")

    # Check manifest
    mfst = json.loads(z.read("manifest.json"))
    so_e = mfst["cert"]["libs/libjsapi_bridge.so"]
    print(f"\nManifest .so: size={so_e['size']}, md5={so_e['md5']}")
    print(f"  Match: {so_e['size'] == so_size and so_e['md5'] == so_md5}")
    print(f"  appid: {mfst['appid']}")
    print(f"  version: {mfst['version']}")

    # Full checksum verification
    ok = 0
    fail = 0
    for info in entries:
        if info.filename == "manifest.json":
            continue
        d = z.read(info.filename)
        e = mfst["cert"].get(info.filename)
        if e:
            if md5(d) == e["md5"] and len(d) == e["size"]:
                ok += 1
            else:
                fail += 1
                print(f"  FAIL: {info.filename}")
    print(f"\nChecksums: {ok} pass, {fail} fail")

    # Compare first entry flags with original
    print(f"\nFirst entry flags: {entries[0].flag_bits:#06x}")
    with zipfile.ZipFile(SRC_AMR, 'r') as zo:
        print(f"Original flags:    {zo.infolist()[0].flag_bits:#06x}")
