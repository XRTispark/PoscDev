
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
Rebuild releases/cvi/loli_cvi_v1.12.113.amr using the CORRECT .so from the device's installed CVI app.
The original 2.2MB .so was a stripped/minimal version that doesn't work properly.
The correct .so is 7.6MB (9.4MB installed) from CVI v1.12.94.
"""
import zipfile
import hashlib
import struct
import zlib
import json
import os
import shutil

X7P_AMR = r"releases/x7p/loli_v1.12.113.amr"
CVI_SO_INSTALLED = r"libs/installed_cvi_original.so"  # 9.4MB installed version
OUTPUT = r"releases/cvi/loli_cvi_v1.12.113_fixed.amr"

# But we need the ORIGINAL .so (7.6MB), not the installed one (9.4MB)
# The installer added debug symbols. Let's check if we can use the installed one directly.
# Actually, let's check the manifest's expected size and MD5 first.

# Read the CVI manifest to get the correct .so size and MD5
tmp = os.environ['TEMP']
cvi_manifest = json.load(open(os.path.join(tmp, 'cvi_installed_manifest.json'), encoding='utf-8-sig'))

so_entry = cvi_manifest['cert']['libs/libjsapi_bridge.so']
original_so_size = so_entry['size']  # 7607052
original_so_md5 = so_entry['md5']    # dc234320b2704f7b514d6c7decda375f

print(f"Original CVI .so (from manifest): size={original_so_size}, md5={original_so_md5}")

# Check installed .so
with open(CVI_SO_INSTALLED, 'rb') as f:
    installed_so = f.read()
installed_md5 = hashlib.md5(installed_so).hexdigest()
print(f"Installed CVI .so: size={len(installed_so)}, md5={installed_md5}")
print(f"Expected: size={original_so_size}, md5={original_so_md5}")
print(f"Match: {len(installed_so) == original_so_size and installed_md5 == original_so_md5}")

# The installed .so is 9.4MB but manifest says 7.6MB
# The installer added debug info. We need the original 7.6MB version.
# Let's try to find it in the local cvi.amr files

# Check local cvi.amr
CVI_AMR_LOCAL = r"cvi.amr"
if os.path.exists(CVI_AMR_LOCAL):
    with zipfile.ZipFile(CVI_AMR_LOCAL, 'r') as z:
        local_so = z.read("libs/libjsapi_bridge.so")
        local_md5 = hashlib.md5(local_so).hexdigest()
        print(f"\nLocal cvi.amr .so: size={len(local_so)}, md5={local_md5}")
        print(f"Match with manifest: {len(local_so) == original_so_size and local_md5 == original_so_md5}")
else:
    print(f"\nLocal cvi.amr not found at {CVI_AMR_LOCAL}")
    # Search for other cvi.amr files
    for f in os.listdir(r"..\.."):
        if 'cvi' in f.lower() and f.endswith('.amr'):
            print(f"  Found: {f}")

# Also check if there's a cvi v1.12.94 amr somewhere
print("\nSearching for cvi amr files...")
for root, dirs, files in os.walk(r"..\.."):
    for f in files:
        if 'cvi' in f.lower() and f.endswith('.amr'):
            fpath = os.path.join(root, f)
            try:
                with zipfile.ZipFile(fpath, 'r') as z:
                    so_data = z.read("libs/libjsapi_bridge.so")
                    so_md5 = hashlib.md5(so_data).hexdigest()
                    print(f"  {f}: .so size={len(so_data)}, md5={so_md5}")
                    if so_md5 == original_so_md5:
                        print(f"    *** MATCH! This is the correct .so ***")
            except:
                pass
