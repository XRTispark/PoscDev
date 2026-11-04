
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
Rebuild releases/cvi/loli_cvi_v1.12.113_fixed.amr using the CORRECT .so from the device.
"""
import zipfile
import hashlib
import json
import os

X7P_AMR = r"releases/x7p/loli_v1.12.113.amr"
CVI_SO_INSTALLED = r"libs/installed_cvi_original.so"
OUTPUT = r"releases/cvi/loli_cvi_v1.12.113_fixed.amr"

# Read the correct .so
with open(CVI_SO_INSTALLED, 'rb') as f:
    correct_so = f.read()

correct_so_md5 = hashlib.md5(correct_so).hexdigest()
correct_so_size = len(correct_so)

print(f"Correct .so: size={correct_so_size}, md5={correct_so_md5}")

# Read original manifest
with zipfile.ZipFile(X7P_AMR, 'r') as z:
    manifest_data = z.read("manifest.json")

# Parse JSON
manifest = json.loads(manifest_data.decode('utf-8'))

# Update the .so entry
old_size = manifest['cert']['libs/libjsapi_bridge.so']['size']
old_md5 = manifest['cert']['libs/libjsapi_bridge.so']['md5']
print(f"Old .so entry: size={old_size}, md5={old_md5}")

manifest['cert']['libs/libjsapi_bridge.so']['size'] = correct_so_size
manifest['cert']['libs/libjsapi_bridge.so']['md5'] = correct_so_md5

# Write back with same formatting
new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False).encode('utf-8')
print(f"Manifest size: {len(new_manifest)} (original: {len(manifest_data)})")

# Rebuild the .amr
print("\nRebuilding .amr...")
with zipfile.ZipFile(X7P_AMR, 'r') as zin:
    with zipfile.ZipFile(OUTPUT, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename == "libs/libjsapi_bridge.so":
                zout.writestr(item.filename, correct_so)
                print(f"  Replaced: {item.filename} ({correct_so_size} bytes)")
            elif item.filename == "manifest.json":
                zout.writestr(item.filename, new_manifest)
                print(f"  Replaced: {item.filename} ({len(new_manifest)} bytes)")
            else:
                data = zin.read(item.filename)
                zout.writestr(item.filename, data)

print(f"\nDone! Output: {OUTPUT}")

# Verify
print("\n=== Verification ===")
with zipfile.ZipFile(OUTPUT, 'r') as z:
    so_data = z.read("libs/libjsapi_bridge.so")
    so_md5 = hashlib.md5(so_data).hexdigest()
    print(f".so: size={len(so_data)}, md5={so_md5}")
    print(f"Expected: size={correct_so_size}, md5={correct_so_md5}")
    print(f"Match: {len(so_data) == correct_so_size and so_md5 == correct_so_md5}")
    
    manifest_check = json.loads(z.read("manifest.json").decode('utf-8'))
    so_entry = manifest_check['cert']['libs/libjsapi_bridge.so']
    print(f"Manifest .so entry: size={so_entry['size']}, md5={so_entry['md5']}")
    print(f"Manifest match: {so_entry['size'] == correct_so_size and so_entry['md5'] == correct_so_md5}")
    
    print(f"Total files: {len(z.namelist())}")

print(f"Output file size: {os.path.getsize(OUTPUT)} bytes")
