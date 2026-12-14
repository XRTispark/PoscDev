import json, os, hashlib

R = r"E:\A CODING\LoliCVi\tools\mock_store"
cat = json.load(open(os.path.join(R, "catalog.json"), encoding="utf-8"))
st = json.load(open(os.path.join(R, "state.json"), encoding="utf-8"))

print("catalog type:", type(cat))
print(json.dumps(cat, ensure_ascii=False)[:1500])
print("\n--- state ---")
print(json.dumps(st, ensure_ascii=False)[:2000])
