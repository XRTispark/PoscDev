#!/usr/bin/env python3
"""Analyze and compare QuickJS bytecode formats between device (0xae) and standard (0xec)."""

import sys

def hexdump(data, offset=0, length=64):
    """Pretty hex dump."""
    lines = []
    for i in range(0, min(length, len(data)), 16):
        chunk = data[offset+i:offset+i+16]
        hex_part = ' '.join(f'{b:02x}' for b in chunk)
        ascii_part = ''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)
        lines.append(f'  {offset+i:06x}: {hex_part:<48s} {ascii_part}')
    return '\n'.join(lines)

def read_file(path):
    with open(path, 'rb') as f:
        return f.read()

# Files to compare
files = {
    'Our compiled (0xec module)': 'app.js.bin',
    'Reference weather app (0xae)': 'reference_app_js.bin',
    'Framework (0xae)': 'framework_js.bin',
    'Util module (0xae)': 'util_js.bin',
    'qjsc output (0xec)': None,  # Will read from bytecode.c
}

print("=" * 70)
print("QuickJS Bytecode Format Analysis")
print("=" * 70)

for name, path in files.items():
    if path is None:
        continue
    try:
        data = read_file(path)
    except:
        print(f"\n{name}: FILE NOT FOUND")
        continue

    print(f"\n{'='*70}")
    print(f"{name}")
    print(f"File: {path}")
    print(f"Size: {len(data)} bytes")
    print(f"First 64 bytes:")
    print(hexdump(data, 0, 64))

    # Parse header
    tag = data[0]
    version = data[1]
    tag_name = {1: 'FUNCTION_BYTECODE', 2: 'MODULE', 3: 'ARRAY', 4: 'TAG_OBJECT',
                5: 'TYPED_ARRAY', 6: 'ARRAY_BUFFER', 7: 'SHARED_ARRAY_BUFFER'}.get(tag, f'UNKNOWN({tag})')
    print(f"Tag: 0x{tag:02x} ({tag_name})")
    print(f"Version: 0x{version:02x}")

    # For module format, try to find module name
    if tag == 2:
        # Module format: tag(1) version(1) ... then module data
        # After tag+version, there's import/export count, then atoms
        print(f"Format: MODULE")
    elif tag == 1:
        # Function bytecode: tag(1) version(1) section_count(1) ...
        print(f"Format: FUNCTION_BYTECODE")

    # Try to decode atoms (simplified)
    # After header, atoms table starts
    # Each atom: length byte(s) + string data
    print(f"\n  Bytes 2-10: {' '.join(f'{b:02x}' for b in data[2:11])}")

# Now compare the qjsc output (our 0xec) with reference (0xae)
print(f"\n{'='*70}")
print("DETAILED COMPARISON")
print(f"{'='*70}")

our = read_file('app.js.bin')
ref = read_file('reference_app_js.bin')

print(f"\nOur bytecode (0xec): {len(our)} bytes, tag=0x{our[0]:02x}, ver=0x{our[1]:02x}")
print(f"Ref bytecode (0xae):  {len(ref)} bytes, tag=0x{ref[0]:02x}, ver=0x{ref[1]:02x}")

# Check if atom strings are readable in both
print("\n--- Our atoms (first readable strings) ---")
our_strings = []
i = 0
while i < min(len(our), 500) and len(our_strings) < 10:
    if i > 2:  # skip header
        b = our[i]
        if 0x02 <= b <= 0x7f:  # plausible string length
            slen = b
            if i + 1 + slen <= len(our):
                s = our[i+1:i+1+slen]
                if all(32 <= c < 127 for c in s) and slen >= 2:
                    our_strings.append((i, s.decode('ascii', errors='replace')))
                    i += 1 + slen
                    continue
    i += 1
for offset, s in our_strings:
    print(f"  @{offset:04x}: \"{s}\"")

print("\n--- Reference atoms (first readable strings) ---")
ref_strings = []
i = 0
while i < min(len(ref), 500) and len(ref_strings) < 10:
    if i > 2:
        b = ref[i]
        if 0x02 <= b <= 0x7f:
            slen = b
            if i + 1 + slen <= len(ref):
                s = ref[i+1:i+1+slen]
                if all(32 <= c < 127 for c in s) and slen >= 2:
                    ref_strings.append((i, s.decode('ascii', errors='replace')))
                    i += 1 + slen
                    continue
    i += 1
for offset, s in ref_strings:
    print(f"  @{offset:04x}: \"{s}\"")

# Check util.js.bin (very small, 219 bytes)
print(f"\n{'='*70}")
print("UTIL.JS.BIN (small reference, 219 bytes)")
print(f"{'='*70}")
util = read_file('util_js.bin')
print(f"Full hex dump ({len(util)} bytes):")
print(hexdump(util, 0, len(util)))

# Check if it's a module or function
print(f"Tag: 0x{util[0]:02x}, Version: 0x{util[1]:02x}")

# Find readable strings
print("\nReadable strings in util:")
i = 2
while i < len(util):
    b = util[i]
    if 0x02 <= b <= 0x7f:
        slen = b
        if i + 1 + slen <= len(util):
            s = util[i+1:i+1+slen]
            if all(32 <= c < 127 for c in s) and slen >= 2:
                print(f"  @{i:04x} (len={slen}): \"{s.decode('ascii', errors='replace')}\"")
                i += 1 + slen
                continue
    i += 1
