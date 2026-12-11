# -*- coding: utf-8 -*-
"""插入 §十·十（多会话并发写入警示），解决 §6.3 里对它的悬空引用。幂等。"""
import io

p = 'docs/接力开发交接文档.md'
s = io.open(p, encoding='utf-8').read()
orig = s
ANCHOR = '## 十一、一句话总结'

block = """## 十·十、本仓库存在多会话并发写入（重要）

2026-12-11 20:00–20:30 期间实测：**至少有两个 AI 会话在同时改这个仓库**。

- 现象：我写文档的同时，文件持续变长（39,182B → 56,119B → 58,411B），内容不是我自己写的，但质量可用，已全部采纳；
  提交 `92df487` 的作者标识与我的完全相同（`LoliCVi <dev@lolicvi.local>`），**单看 git 历史无法区分是谁写的**。
- 已确认不是本机别的进程干的：进程表里没有第二个 `node` / `git`，`.git/*.lock` 也不存在 → 是另一个会话进程。
- **后果与纪律**：
  1. 每次 `git commit` 前必须重新跑 `git status`，不能凭上一次的结果提交（否则会漏掉或误提交别人的半成品）。
  2. **绝对不要 `git add work/` 或 `git add -A`**。曾有一次对端把 `src/app.json` 临时裁成 3 页来验证构建，
     若被整目录 `add` 进去，会把「16 页声明」这个真实状态覆盖成调试态。
  3. 改同一个文件前先 `read` 一次拿最新内容，`edit` 的 `old_string` 要足够独特，避免踩到对端刚改过的行。
  4. 冲突时**以实测为准**，不以任何一方的文档描述为准。

---

"""

if '## 十·十、本仓库存在多会话并发写入' not in s:
    assert ANCHOR in s, 'anchor missing'
    s = s.replace(ANCHOR, block + ANCHOR, 1)
    io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
    print('inserted, %d -> %d' % (len(orig), len(s)))
else:
    print('already present')
