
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
Rebuild releases/cvi/loli_cvi_v1.12.115.amr using the CORRECT .so from the device.
Method: Replace the 64-bit X7P .so with the 32-bit CVI .so from the working CVI app,
update manifest.json with correct size and MD5, rebuild ZIP.
"""
import zipfile
import hashlib
import json
import os

INPUT_AMR = r"releases/x7p/loli_v1.12.115.amr"
CVI_SO_PATH = r"libs/installed_cvi_original.so"
OUTPUT = r"releases/cvi/loli_cvi_v1.12.115.amr"

# Read the correct 32-bit CVI .so (pulled from device's working CVI v1.12.94 app)
with open(CVI_SO_PATH, 'rb') as f:
    correct_so = f.read()

correct_so_md5 = hashlib.md5(correct_so).hexdigest()
correct_so_size = len(correct_so)
print(f"CVI .so: size={correct_so_size}, md5={correct_so_md5}")

# Read original manifest
with zipfile.ZipFile(INPUT_AMR, 'r') as z:
    manifest_data = z.read("manifest.json")

manifest = json.loads(manifest_data.decode('utf-8'))

old_size = manifest['cert']['libs/libjsapi_bridge.so']['size']
old_md5 = manifest['cert']['libs/libjsapi_bridge.so']['md5']
print(f"Original X7P .so: size={old_size}, md5={old_md5}")

# Update .so entry
manifest['cert']['libs/libjsapi_bridge.so']['size'] = correct_so_size
manifest['cert']['libs/libjsapi_bridge.so']['md5'] = correct_so_md5

# Write back preserving format
new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False).encode('utf-8')
print(f"Manifest: {len(new_manifest)} bytes (original: {len(manifest_data)})")

# Rebuild ZIP
print("\nRebuilding .amr...")
with zipfile.ZipFile(INPUT_AMR, 'r') as zin:
    with zipfile.ZipFile(OUTPUT, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename == "libs/libjsapi_bridge.so":
                zout.writestr(item.filename, correct_so)
                print(f"  Replaced: {item.filename}")
            elif item.filename == "manifest.json":
                zout.writestr(item.filename, new_manifest)
                print(f"  Replaced: {item.filename}")
            else:
                data = zin.read(item.filename)
                zout.writestr(item.filename, data)

# Verify
print("\n=== Verification ===")
with zipfile.ZipFile(OUTPUT, 'r') as z:
    so_data = z.read("libs/libjsapi_bridge.so")
    so_md5 = hashlib.md5(so_data).hexdigest()
    print(f".so: size={len(so_data)}, md5={so_md5}")
    print(f"Match: {len(so_data) == correct_so_size and so_md5 == correct_so_md5}")
    
    m = json.loads(z.read("manifest.json").decode('utf-8'))
    e = m['cert']['libs/libjsapi_bridge.so']
    print(f"Manifest: size={e['size']}, md5={e['md5']}")
    print(f"Manifest match: {e['size'] == correct_so_size and e['md5'] == correct_so_md5}")
    print(f"appid: {m.get('appid')}")
    print(f"version: {m.get('version')}")
    print(f"Total files: {len(z.namelist())}")

print(f"\nOutput: {os.path.getsize(OUTPUT)} bytes")
