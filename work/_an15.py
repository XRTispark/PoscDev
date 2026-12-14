import json, os

R = r"E:\A CODING\LoliCVi\tools\mock_store"
cat = json.load(open(os.path.join(R, "data", "catalog.json"), encoding="utf-8"))
print("top keys:", list(cat)[:20] if isinstance(cat, dict) else type(cat))

def walk(o, path=""):
    if isinstance(o, dict):
        s = json.dumps(o, ensure_ascii=False)
        if "8001793430496591" in s:
            if all(not isinstance(v, (dict, list)) for v in o.values()):
                print("\n>>>", path)
                print(json.dumps(o, ensure_ascii=False, indent=1)[:1200])
                return
        for k, v in o.items():
            walk(v, path + "/" + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            walk(v, path + "[%d]" % i)

walk(cat)
