import json, io, os

path = r"E:\A CODING\LoliCVi\.analysis\session-context\session.v4.jsonl"
out_dir = r"E:\A CODING\LoliCVi\.analysis\session-context"
rows = []
with open(path, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line: continue
        try: rows.append(json.loads(line))
        except Exception: pass

def texts(obj):
    out = []
    if isinstance(obj, str): out.append(obj)
    elif isinstance(obj, dict):
        for v in obj.values(): out.extend(texts(v))
    elif isinstance(obj, list):
        for v in obj: out.extend(texts(v))
    return out

def clean_body(r):
    # for assistant/message, data is a dict with content blocks; grab only the big "text" strings
    d = r.get("data")
    chunks = texts(d)
    # dedupe & keep substantial strings, drop tiny chunk fragments
    seen = set(); parts = []
    for c in chunks:
        c = c.strip()
        if len(c) < 40: continue
        if c in seen: continue
        seen.add(c)
        parts.append(c)
    return "\n".join(parts)

# dump rows 1520..end, only message-ish types, to a readable file
with io.open(os.path.join(out_dir, "tail_messages.txt"), "w", encoding="utf-8") as f:
    for idx in range(1520, len(rows)):
        r = rows[idx]
        t = r.get("type", "")
        if t not in ("user/message", "assistant/message", "system/message",
                     "goal/change", "todo/write", "deliverables/presented",
                     "session/title", "agent/inbox/spliced"):
            continue
        f.write("\n" + "=" * 90 + "\n")
        f.write(f"[{idx}] type={t} seq={r.get('seq')}\n")
        f.write("-" * 90 + "\n")
        f.write(clean_body(r)[:12000] + "\n")

print("done, total rows", len(rows))
