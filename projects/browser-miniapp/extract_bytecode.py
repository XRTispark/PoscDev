#!/usr/bin/env python3

# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

"""Extract bytecode from qjsc-generated C file and patch version to match device."""

import re
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

DEVICE_BC_VERSION = 0xae

def main():
    c_file = os.path.join(SCRIPT_DIR, "app_bytecode.c")
    if not os.path.exists(c_file):
        print(f"Error: {c_file} not found. Run qjsc first.")
        sys.exit(1)

    with open(c_file, "r", encoding="utf-8") as f:
        content = f.read()

    # Extract size
    size_match = re.search(r'qjsc_app_source_size\s*=\s*(\d+)', content)
    if not size_match:
        print("Error: could not find size in C file")
        sys.exit(1)
    expected_size = int(size_match.group(1))
    print(f"Expected bytecode size: {expected_size}")

    # Extract byte array
    # The array looks like: const uint8_t qjsc_app_source[N] = { 0x02, 0xec, ... };
    array_match = re.search(r'qjsc_app_source\[\d+\]\s*=\s*\{([^}]+)\}', content, re.DOTALL)
    if not array_match:
        print("Error: could not find byte array in C file")
        sys.exit(1)

    array_text = array_match.group(1)

    # Parse hex bytes
    hex_values = re.findall(r'0x([0-9a-fA-F]{2})', array_text)
    bytecode = bytes(int(h, 16) for h in hex_values)
    print(f"Extracted {len(bytecode)} bytes")

    if len(bytecode) != expected_size:
        print(f"Warning: size mismatch! Expected {expected_size}, got {len(bytecode)}")

    # Show original header
    tag = bytecode[0]
    version = bytecode[1]
    flags = bytecode[2]
    print(f"Original: tag=0x{tag:02x}, version=0x{version:02x} ({version}), flags=0x{flags:02x}")
    print(f"First 32 bytes: {bytecode[:32].hex()}")

    # Patch bytecode
    patched = bytearray(bytecode)

    # Change version from 0xec to 0xae (device's version)
    patched[1] = DEVICE_BC_VERSION

    # Change tag from 0x02 (module) to 0x01 (bytecode) if needed
    if patched[0] == 0x02:
        patched[0] = 0x01
        print("Changed tag: 0x02 (module) -> 0x01 (bytecode)")

    print(f"Patched:  tag=0x{patched[0]:02x}, version=0x{patched[1]:02x} ({patched[1]}), flags=0x{patched[2]:02x}")
    print(f"First 4 bytes: {bytes(patched[:4]).hex()}")

    # Compare with weather app bytecode
    weather_path = "weather_app_js.bin"
    if os.path.exists(weather_path):
        with open(weather_path, "rb") as f:
            weather = f.read()
        print(f"\nWeather app header: tag=0x{weather[0]:02x}, version=0x{weather[1]:02x}, flags=0x{weather[2]:02x}")
        print(f"Our header:        tag=0x{patched[0]:02x}, version=0x{patched[1]:02x}, flags=0x{patched[2]:02x}")

    # Save
    out_path = os.path.join(SCRIPT_DIR, "app.js.bin")
    with open(out_path, "wb") as f:
        f.write(patched)

    print(f"\nBytecode saved: {out_path}")
    print(f"Size: {len(patched)} bytes")


if __name__ == "__main__":
    main()
