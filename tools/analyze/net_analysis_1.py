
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
Deep analysis: Compare X7P (64-bit) vs CVI (32-bit) .so symbols
"""
import zipfile
import struct

CVI_SO_SOURCE = r"releases/cvi/loli_cvi_v1.12.106.amr"
X7P_AMR = r"releases/x7p/loli_v1.12.113.amr"

def get_so_symbols_64(data):
    """Extract exported symbols from 64-bit ELF .so"""
    e_shoff = struct.unpack_from('<Q', data, 0x28)[0]
    e_shentsize = struct.unpack_from('<H', data, 0x3A)[0]
    e_shnum = struct.unpack_from('<H', data, 0x3C)[0]
    e_shstrndx = struct.unpack_from('<H', data, 0x3E)[0]
    
    shstrtab_offset = struct.unpack_from('<Q', data, e_shoff + e_shstrndx * e_shentsize + 0x18)[0]
    shstrtab_size = struct.unpack_from('<Q', data, e_shoff + e_shstrndx * e_shentsize + 0x20)[0]
    shstrtab = data[shstrtab_offset:shstrtab_offset + shstrtab_size]
    
    def get_section_name(offset):
        end = shstrtab.find(b'\x00', offset)
        return shstrtab[offset:end].decode('ascii', errors='replace')
    
    dynsym_offset = dynsym_size = dynstr_offset = dynstr_size = 0
    for i in range(e_shnum):
        sh_offset = e_shoff + i * e_shentsize
        sh_name = struct.unpack_from('<I', data, sh_offset)[0]
        name = get_section_name(sh_name)
        if name == '.dynsym':
            dynsym_offset = struct.unpack_from('<Q', data, sh_offset + 0x18)[0]
            dynsym_size = struct.unpack_from('<Q', data, sh_offset + 0x20)[0]
        elif name == '.dynstr':
            dynstr_offset = struct.unpack_from('<Q', data, sh_offset + 0x18)[0]
            dynstr_size = struct.unpack_from('<Q', data, sh_offset + 0x20)[0]
    
    symbols = []
    entry_size = 24
    num_syms = dynsym_size // entry_size
    
    for i in range(num_syms):
        sym_offset = dynsym_offset + i * entry_size
        st_name = struct.unpack_from('<I', data, sym_offset)[0]
        st_info = data[sym_offset + 4]
        st_shndx = struct.unpack_from('<H', data, sym_offset + 6)[0]
        
        name_end = data.find(b'\x00', dynstr_offset + st_name)
        name = data[dynstr_offset + st_name:name_end].decode('ascii', errors='replace')
        
        bind = (st_info >> 4) & 0xF
        stype = st_info & 0xF
        
        if name and bind in (1, 2) and st_shndx != 0:
            symbols.append(name)
    
    return set(symbols)

def get_so_symbols_32(data):
    """Extract exported symbols from 32-bit ELF .so"""
    e_shoff = struct.unpack_from('<I', data, 0x20)[0]
    e_shentsize = struct.unpack_from('<H', data, 0x2E)[0]
    e_shnum = struct.unpack_from('<H', data, 0x30)[0]
    e_shstrndx = struct.unpack_from('<H', data, 0x32)[0]
    
    shstrtab_offset = struct.unpack_from('<I', data, e_shoff + e_shstrndx * e_shentsize + 0x10)[0]
    shstrtab_size = struct.unpack_from('<I', data, e_shoff + e_shstrndx * e_shentsize + 0x14)[0]
    shstrtab = data[shstrtab_offset:shstrtab_offset + shstrtab_size]
    
    def get_section_name(offset):
        end = shstrtab.find(b'\x00', offset)
        return shstrtab[offset:end].decode('ascii', errors='replace')
    
    dynsym_offset = dynsym_size = dynstr_offset = dynstr_size = 0
    for i in range(e_shnum):
        sh_offset = e_shoff + i * e_shentsize
        sh_name = struct.unpack_from('<I', data, sh_offset)[0]
        name = get_section_name(sh_name)
        if name == '.dynsym':
            dynsym_offset = struct.unpack_from('<I', data, sh_offset + 0x10)[0]
            dynsym_size = struct.unpack_from('<I', data, sh_offset + 0x14)[0]
        elif name == '.dynstr':
            dynstr_offset = struct.unpack_from('<I', data, sh_offset + 0x10)[0]
            dynstr_size = struct.unpack_from('<I', data, sh_offset + 0x14)[0]
    
    symbols = []
    entry_size = 16  # Elf32_Sym
    num_syms = dynsym_size // entry_size
    
    for i in range(num_syms):
        sym_offset = dynsym_offset + i * entry_size
        st_name = struct.unpack_from('<I', data, sym_offset)[0]
        st_info = data[sym_offset + 12]
        st_other = data[sym_offset + 13]
        st_shndx = struct.unpack_from('<H', data, sym_offset + 14)[0]
        
        name_end = data.find(b'\x00', dynstr_offset + st_name)
        name = data[dynstr_offset + st_name:name_end].decode('ascii', errors='replace')
        
        bind = (st_info >> 4) & 0xF
        stype = st_info & 0xF
        
        if name and bind in (1, 2) and st_shndx != 0:
            symbols.append(name)
    
    return set(symbols)

# Load both .so files
with zipfile.ZipFile(X7P_AMR, 'r') as z:
    x7p_so = z.read("libs/libjsapi_bridge.so")
with zipfile.ZipFile(CVI_SO_SOURCE, 'r') as z:
    cvi_so = z.read("libs/libjsapi_bridge.so")

x7p_syms = get_so_symbols_64(x7p_so)
cvi_syms = get_so_symbols_32(cvi_so)

print(f"X7P (64-bit) exported symbols: {len(x7p_syms)}")
print(f"CVI (32-bit) exported symbols: {len(cvi_syms)}")

# Compare
only_x7p = x7p_syms - cvi_syms
only_cvi = cvi_syms - x7p_syms
common = x7p_syms & cvi_syms

print(f"\nCommon: {len(common)}")
print(f"Only in X7P (missing from CVI): {len(only_x7p)}")
for s in sorted(only_x7p):
    print(f"  - {s}")

print(f"\nOnly in CVI (not in X7P): {len(only_cvi)}")
for s in sorted(only_cvi):
    print(f"  + {s}")

# Check for DatasBridge / JSBridge class methods specifically
print("\n" + "=" * 60)
print("DatasBridge / JSB API methods comparison")
print("=" * 60)
for s in sorted(common):
    if any(k in s.lower() for k in ['datasbridge', 'jsb', 'bridge', 'jsapi', 'DatasBridge']):
        print(f"  ✓ {s}")
