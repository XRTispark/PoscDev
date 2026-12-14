import json, os
R = r"E:\A CODING\LoliCVi\tools\mock_store"
cat = json.load(open(os.path.join(R, "data", "catalog.json"), encoding="utf-8"))
for a in cat["apps"]:
    s = json.dumps(a, ensure_ascii=False)
    if "随机图片" in s or "8001793430496591" in s:
        print(json.dumps(a, ensure_ascii=False, indent=2))
print("\n--- state.json ---")
print(open(os.path.join(R, "state.json"), encoding="utf-8").read()[:2500])
