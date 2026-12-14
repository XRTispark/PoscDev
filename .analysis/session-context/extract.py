import json, io, re, os

path = r"E:\A CODING\LoliCVi\.analysis\session-context\session.v4.jsonl"
out_dir = r"E:\A CODING\LoliCVi\.analysis\session-context"
rows = []
with open(path, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line: continue
        try: rows.append(json.loads(line))
        except Exception: pass

def texts(obj, depth=0):
    """recursively collect all string values"""
    out = []
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            out.extend(texts(v, depth+1))
    elif isinstance(obj, list):
        for v in obj:
            out.extend(texts(v, depth+1))
    return out

# 1) dump all user/message-ish rows to a file
with io.open(os.path.join(out_dir, "all_messages.txt"), "w", encoding="utf-8") as f:
    for idx, r in enumerate(rows):
        t = r.get("type", "")
        if t in ("user/message", "assistant/message", "system/message",
                 "developer/message", "session/title", "goal/change",
                 "todo/write", "deliverables/presented", "agent/inbox/spliced"):
            d = r.get("data")
            chunks = texts(d)
            body = "\n".join(c for c in chunks if len(c) > 1)
            f.write("\n" + "=" * 80 + "\n")
            f.write(f"[{idx}] type={t} seq={r.get('seq')} time={r.get('time')}\n")
            f.write("-" * 80 + "\n")
            f.write(body[:6000] + "\n")

# 2) keyword hits across every row (all strings joined)
kws = ["loli3", "loli 3", "3.0miniapp", "步骤2", "步骤 2", "重写路线",
       "计算器", "桌面", "设置页", "重写", "SDK", "aiot-vue-cli", "next", "下一步"]
hits = {k: [] for k in kws}
for idx, r in enumerate(rows):
    joined = "\n".join(texts(r))
    for k in kws:
        if k.lower() in joined.lower():
            hits[k].append(idx)

with io.open(os.path.join(out_dir, "keyword_hits.txt"), "w", encoding="utf-8") as f:
    for k, idxs in hits.items():
        f.write(f"{k}: {len(idxs)} rows -> {idxs[:60]}\n")

# 3) dump the FULL raw text of rows that mention loli3 / 步骤 / 重写 to a file
special = sorted(set(hits["loli3"] + hits["loli 3"] + hits["3.0miniapp"] +
                     hits["步骤2"] + hits["步骤 2"] + hits["重写路线"] + hits["重写"]))
with io.open(os.path.join(out_dir, "special_rows.txt"), "w", encoding="utf-8") as f:
    for idx in special:
        r = rows[idx]
        f.write("\n" + "=" * 80 + "\n")
        f.write(f"[{idx}] type={r.get('type')} seq={r.get('seq')}\n")
        f.write("-" * 80 + "\n")
        body = "\n".join(c for c in texts(r.get("data")) if len(c) > 1)
        f.write(body[:8000] + "\n")

print("done. special rows:", len(special))
for k in kws:
    print(k, len(hits[k]))
