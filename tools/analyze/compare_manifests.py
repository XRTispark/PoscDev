import json, os

tmp = os.environ['TEMP']
loli = json.load(open(os.path.join(tmp, 'loli_manifest.json'), encoding='utf-8-sig'))
cvi = json.load(open(os.path.join(tmp, 'cvi_manifest.json'), encoding='utf-8-sig'))

print("=== Loli (8001687764241341) full manifest ===")
print(json.dumps(loli, indent=2, ensure_ascii=False)[:3000])

print("\n\n=== CVI (8001768662037876) full manifest ===")
print(json.dumps(cvi, indent=2, ensure_ascii=False)[:3000])
