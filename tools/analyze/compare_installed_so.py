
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
Compare the two installed .so files to understand what the installer did to the CVI original
"""
import struct

# Read both files
with open(r"libs/installed_cvi_original.so", "rb") as f:
    cvi_data = f.read()
with open(r"libs/installed_loli_ported.so", "rb") as f:
    loli_data = f.read()

print(f"CVI original (installed): {len(cvi_data)} bytes")
print(f"Loli ported (installed): {len(loli_data)} bytes")
print(f"Difference: {len(cvi_data) - len(loli_data)} bytes")

# Check ELF headers
print(f"\n=== CVI original ELF header ===")
print(f"Magic: {cvi_data[:4]}")
ei_class = cvi_data[4]
print(f"Class: {'32-bit' if ei_class == 1 else '64-bit'}")
ei_data_encoding = cvi_data[5]
print(f"Encoding: {'LE' if ei_data_encoding == 1 else 'BE'}")
e_type = struct.unpack_from('<H', cvi_data, 16)[0]
print(f"Type: {e_type} ({'DYN' if e_type == 3 else 'OTHER'})")
e_machine = struct.unpack_from('<H', cvi_data, 18)[0]
print(f"Machine: {e_machine} ({'ARM' if e_machine == 40 else 'OTHER'})")

print(f"\n=== Loli ported ELF header ===")
print(f"Magic: {loli_data[:4]}")
ei_class = loli_data[4]
print(f"Class: {'32-bit' if ei_class == 1 else '64-bit'}")
ei_data_encoding = loli_data[5]
print(f"Encoding: {'LE' if ei_data_encoding == 1 else 'BE'}")
e_type = struct.unpack_from('<H', loli_data, 16)[0]
print(f"Type: {e_type} ({'DYN' if e_type == 3 else 'OTHER'})")
e_machine = struct.unpack_from('<H', loli_data, 18)[0]
print(f"Machine: {e_machine} ({'ARM' if e_machine == 40 else 'OTHER'})")

# Parse section headers for both
def parse_elf32_sections(data):
    e_shoff = struct.unpack_from('<I', data, 0x20)[0]
    e_shentsize = struct.unpack_from('<H', data, 0x2E)[0]
    e_shnum = struct.unpack_from('<H', data, 0x30)[0]
    e_shstrndx = struct.unpack_from('<H', data, 0x32)[0]
    
    # Get section header string table
    shstrtab_offset = struct.unpack_from('<I', data, e_shoff + e_shstrndx * e_shentsize + 0x10)[0]
    shstrtab_size = struct.unpack_from('<I', data, e_shoff + e_shstrndx * e_shentsize + 0x14)[0]
    shstrtab = data[shstrtab_offset:shstrtab_offset + shstrtab_size]
    
    sections = []
    for i in range(e_shnum):
        sh_offset = e_shoff + i * e_shentsize
        sh_name = struct.unpack_from('<I', data, sh_offset)[0]
        sh_type = struct.unpack_from('<I', data, sh_offset + 4)[0]
        sh_offset_val = struct.unpack_from('<I', data, sh_offset + 0x10)[0]
        sh_size = struct.unpack_from('<I', data, sh_offset + 0x14)[0]
        
        name_end = shstrtab.find(b'\x00', sh_name)
        name = shstrtab[sh_name:name_end].decode('ascii', errors='replace')
        sections.append({'name': name, 'type': sh_type, 'offset': sh_offset_val, 'size': sh_size})
    
    return sections

cvi_sections = parse_elf32_sections(cvi_data)
loli_sections = parse_elf32_sections(loli_data)

print(f"\n=== CVI original sections ({len(cvi_sections)}) ===")
for s in cvi_sections:
    print(f"  {s['name']:30s} type={s['type']:2d} offset={s['offset']:08x} size={s['size']:08x}")

print(f"\n=== Loli ported sections ({len(loli_sections)}) ===")
for s in loli_sections:
    print(f"  {s['name']:30s} type={s['type']:2d} offset={s['offset']:08x} size={s['size']:08x}")

# Check if CVI original has extra sections
cvi_section_names = set(s['name'] for s in cvi_sections)
loli_section_names = set(s['name'] for s in loli_sections)

print(f"\n=== Sections only in CVI ===")
for s in sorted(cvi_section_names - loli_section_names):
    print(f"  + {s}")

print(f"\n=== Sections only in Loli ===")
for s in sorted(loli_section_names - cvi_section_names):
    print(f"  - {s}")

# Check for appended data
print(f"\n=== Checking for appended data ===")
# The last section's end
cvi_last_end = max(s['offset'] + s['size'] for s in cvi_sections if s['type'] != 0 and s['size'] > 0)
loli_last_end = max(s['offset'] + s['size'] for s in loli_sections if s['type'] != 0 and s['size'] > 0)
print(f"CVI: last section ends at {cvi_last_end:#x}, file size {len(cvi_data):#x}, trailing: {len(cvi_data) - cvi_last_end} bytes")
print(f"Loli: last section ends at {loli_last_end:#x}, file size {len(loli_data):#x}, trailing: {len(loli_data) - loli_last_end} bytes")

# Check program headers
def parse_elf32_segments(data):
    e_phoff = struct.unpack_from('<I', data, 0x1C)[0]
    e_phentsize = struct.unpack_from('<H', data, 0x2A)[0]
    e_phnum = struct.unpack_from('<H', data, 0x2C)[0]
    
    segments = []
    for i in range(e_phnum):
        ph_offset = e_phoff + i * e_phentsize
        p_type = struct.unpack_from('<I', data, ph_offset)[0]
        p_offset = struct.unpack_from('<I', data, ph_offset + 4)[0]
        p_filesz = struct.unpack_from('<I', data, ph_offset + 0x10)[0]
        p_memsz = struct.unpack_from('<I', data, ph_offset + 0x14)[0]
        segments.append({'type': p_type, 'offset': p_offset, 'filesz': p_filesz, 'memsz': p_memsz})
    return segments

cvi_segs = parse_elf32_segments(cvi_data)
loli_segs = parse_elf32_segments(loli_data)

print(f"\n=== CVI original segments ({len(cvi_segs)}) ===")
for s in cvi_segs:
    print(f"  type={s['type']:2d} offset={s['offset']:08x} filesz={s['filesz']:08x} memsz={s['memsz']:08x}")

print(f"\n=== Loli ported segments ({len(loli_segs)}) ===")
for s in loli_segs:
    print(f"  type={s['type']:2d} offset={s['offset']:08x} filesz={s['filesz']:08x} memsz={s['memsz']:08x}")

# Compare dynamic dependencies
import re
def get_strings(data, min_len=5):
    return set(s.decode('ascii', errors='replace') for s in re.findall(rb'[\x20-\x7e]{' + str(min_len).encode() + rb',}', data))

cvi_strs = get_strings(cvi_data)
loli_strs = get_strings(loli_data)

print(f"\n=== Strings comparison ===")
print(f"CVI strings: {len(cvi_strs)}")
print(f"Loli strings: {len(loli_strs)}")

# Check for .so dependencies
cvi_deps = [s for s in cvi_strs if s.endswith('.so') or '.so.' in s]
loli_deps = [s for s in loli_strs if s.endswith('.so') or '.so.' in s]
print(f"\nCVI .so deps: {sorted(cvi_deps)}")
print(f"\nLoli .so deps: {sorted(loli_deps)}")

# Strings only in CVI
cvi_only = cvi_strs - loli_strs
loli_only = loli_strs - cvi_strs

print(f"\n=== Strings only in CVI ({len(cvi_only)}) ===")
# Show interesting ones (skip mangled C++ names)
for s in sorted(cvi_only):
    if not s.startswith('_Z') and len(s) > 10 and len(s) < 100:
        print(f"  + {s}")
