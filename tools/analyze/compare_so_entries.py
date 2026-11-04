import json, os

tmp = os.environ['TEMP']
cvi = json.load(open(os.path.join(tmp, 'cvi_installed_manifest.json'), encoding='utf-8-sig'))
loli = json.load(open(os.path.join(tmp, 'loli_installed_manifest.json'), encoding='utf-8-sig'))

# Find .so entries in both manifests
print("=== .so entries comparison ===")
for k, v in cvi.get('cert', {}).items():
    if '.so' in k:
        print(f"CVI  {k}: size={v['size']}, md5={v['md5']}")

for k, v in loli.get('cert', {}).items():
    if '.so' in k:
        print(f"Loli {k}: size={v['size']}, md5={v['md5']}")

# Check if CVI has different base module
print("\n=== Base module comparison ===")
for k, v in cvi.get('cert', {}).items():
    if k.startswith('base'):
        print(f"CVI  {k}: size={v['size']}, md5={v['md5']}")
for k, v in loli.get('cert', {}).items():
    if k.startswith('base'):
        print(f"Loli {k}: size={v['size']}, md5={v['md5']}")

# Check desktop module
print("\n=== Desktop module comparison ===")
for k, v in cvi.get('cert', {}).items():
    if k == 'desktop.js.bin':
        print(f"CVI  {k}: size={v['size']}, md5={v['md5']}")
for k, v in loli.get('cert', {}).items():
    if k == 'desktop.js.bin':
        print(f"Loli {k}: size={v['size']}, md5={v['md5']}")

# Total file count
print(f"\nCVI file count: {len(cvi.get('cert', {}))}")
print(f"Loli file count: {len(loli.get('cert', {}))}")

# Version
print(f"\nCVI version: {cvi.get('version')}")
print(f"Loli version: {loli.get('version')}")
