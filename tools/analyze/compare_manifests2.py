import json, os

tmp = os.environ['TEMP']
loli = json.load(open(os.path.join(tmp, 'loli_installed_manifest.json'), encoding='utf-8-sig'))
cvi = json.load(open(os.path.join(tmp, 'cvi_installed_manifest.json'), encoding='utf-8-sig'))

print("=== Loli ported manifest (full) ===")
print(json.dumps(loli, indent=2, ensure_ascii=False)[:5000])

print("\n\n=== CVI original manifest (full) ===")
print(json.dumps(cvi, indent=2, ensure_ascii=False)[:5000])
