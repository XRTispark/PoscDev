import json, sys

path = r"E:\A CODING\LoliCVi\.analysis\session-context\session.v4.jsonl"
rows = []
with open(path, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line: continue
        try: rows.append(json.loads(line))
        except Exception: pass

def text_of(d):
    """extract human-readable text from a data payload"""
    if not isinstance(d, dict): return ""
    # common shapes
    for key in ("content", "text", "message", "prompt"):
        v = d.get(key)
        if isinstance(v, str): return v
        if isinstance(v, list):
            parts = []
            for item in v:
                if isinstance(item, str): parts.append(item)
                elif isinstance(item, dict):
                    for k in ("text","content","value"):
                        if isinstance(item.get(k), str): parts.append(item[k]); break
            if parts: return "\n".join(parts)
    # nested
    for key in ("message","data","payload","body","result"):
        v = d.get(key)
        if isinstance(v, dict):
            t = text_of(v)
            if t: return t
    return ""

print("=== USER MESSAGES ===")
for r in rows:
    if r.get("type") == "user/message":
        d = r.get("data", {})
        t = text_of(d)
        print("\n---", r.get("seq"), r.get("time"), "---")
        print(t[:2000])

print("\n\n=== GOAL CHANGES ===")
for r in rows:
    if r.get("type") == "goal/change":
        print(json.dumps(r.get("data"), ensure_ascii=False)[:1500])
