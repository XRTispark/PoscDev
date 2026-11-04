
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import json, os

extract_dir = 'work/_extract_800177'
manifest_path = os.path.join(extract_dir, 'manifest.json')
with open(manifest_path, 'rb') as f:
    manifest = json.loads(f.read().decode('utf-8-sig'))

incomplete = []
missing = []
for key, val in manifest['cert'].items():
    fpath = os.path.join(extract_dir, key.replace('/', os.sep))
    if not os.path.isfile(fpath):
        missing.append(key)
    elif os.path.getsize(fpath) != val['size']:
        actual = os.path.getsize(fpath)
        incomplete.append((key, actual, val['size']))

total = len(manifest['cert'])
complete = total - len(incomplete) - len(missing)
print(f'manifest cert total: {total}')
print(f'complete: {complete}')
print(f'truncated: {len(incomplete)}')
print(f'missing: {len(missing)}')

if incomplete:
    print(f'\nTruncated files:')
    for key, actual, expected in incomplete:
        print(f'  {key}: {actual} / {expected} (missing {expected - actual})')

if missing:
    print(f'\nMissing files (first 30):')
    for key in missing[:30]:
        print(f'  {key}')
    if len(missing) > 30:
        print(f'  ... total {len(missing)}')

# .so architecture
print(f'\n=== .so architecture ===')
for relpath in ['libs/arm64-orange/libjsapi_browser.so', 'libs/libjsapi_browser_12345.so']:
    fpath = os.path.join(extract_dir, relpath.replace('/', os.sep))
    with open(fpath, 'rb') as f:
        header = f.read(20)
    bits = '64-bit' if header[4]==2 else '32-bit'
    print(f'  {relpath}: {bits}')

# arch dirs in libs/
print(f'\n=== libs/ subdirs ===')
arch_dirs = set()
for key in manifest['cert']:
    if key.startswith('libs/'):
        parts = key.split('/')
        if len(parts) >= 2:
            arch_dirs.add(parts[1])
print(f'  {arch_dirs}')

# DeviceIdentity check
print(f'\n=== DeviceIdentity check ===')
for fname in ['app.js', 'index.js', 'frame.js']:
    fpath = os.path.join(extract_dir, fname)
    if os.path.isfile(fpath):
        with open(fpath, 'rb') as f:
            data = f.read()
        for kw in [b'DeviceIdentity', b'deviceIdentity', b'NATIVE BRIDGE', b'cloudbrowser', b'CloudBrowser', b'wpe']:
            if kw in data:
                print(f'  {fname}: contains {kw.decode()}')

# Check for other arch dirs (arm32, aarch32, cvi, etc)
print(f'\n=== All path prefixes ===')
prefixes = set()
for key in manifest['cert']:
    parts = key.split('/')
    if len(parts) >= 2:
        prefixes.add('/'.join(parts[:2]))
for p in sorted(prefixes):
    print(f'  {p}')
