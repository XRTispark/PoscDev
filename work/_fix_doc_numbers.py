# -*- coding: utf-8 -*-
"""把交接文档里因提交后失效的统计数字改为当前实测值。幂等，可重复运行。"""
import io

p = 'docs/接力开发交接文档.md'
s = io.open(p, encoding='utf-8').read()
orig = s

subs = [
    ("之后 141 项改动未提交",
     "之后 141 项改动已按第六节分类提交完毕（`338fffd`→`34040d9`，5 个提交），工作区已收口"),
    ("git 共 **42 个提交**，最后一次是 `ebbf33d`（2026-11-16）。",
     "git 共 **47 个提交**，最后一次是 `34040d9`（2026-12-11，接力文档与源码分批入库）。"),
    ("- 子目录：`reports/`（12 个独立 HTML 分析报告）",
     "- 子目录：`reports/`（11 个独立 HTML 分析报告）"),
    ("`git status` 实测 **141 项 = 8 项已修改 + 133 项未跟踪**（12-11 20:01 复核；`--untracked-files=all` 展开为 **2068 个文件**）。分类如下，**建议按「该提交 / 该忽略」两堆处理**：",
     "`git status` **已完成收口**。12-11 20:01 时为 141 项（8 改 + 133 未跟踪，展开 2068 个文件），"
     "按本节分类提交（`338fffd`→`34040d9`，5 个提交）后，**12-11 20:24 实测仅剩 2 项**（见 §6.3）。\n"
     "下表保留为「如果又出现未提交改动，该怎么分类」的判据："),
    ("> 排除后实测 **141 项 = 8 已修改 + 133 未跟踪**。",
     "> 排除后实测 141 项 = 8 已修改 + 133 未跟踪（这些已于 12-11 提交清零，见 §6.3）。"),
    ("- [ ] `git status` 看 141 项改动，按六节分类，先提交「应该提交」那批",
     "- [ ] `git status` 应只剩 2 项（12-11 已收口，见 §6.3）；若又变多，按六节分类处理"),
    ("| `git status` 条目 | `git status --porcelain` | ✅ 141 项（8 改 + 133 未跟踪），展开为 2068 个文件 |",
     "| `git status` 条目 | `git status --porcelain` | ✅ 已从 141 项收口到 **2 项**（5 个提交，见 §6.3） |"),
    ("7. 有疑问先 `git log --oneline` 找对应提交，42 个提交里几乎每个坑都有记录。",
     "7. 有疑问先 `git log --oneline` 找对应提交，47 个提交里几乎每个坑都有记录。"),
]

missed = []
for a, b in subs:
    if a in s:
        s = s.replace(a, b)
    else:
        missed.append(a[:60])

# 追加 §6.3（若尚未存在）
if '### 6.3 收口结果' not in s:
    anchor = '## 七、待开发情况（按优先级）'
    block = """### 6.3 收口结果（12-11 20:24 实测）

第六节列出的 141 项已按「该提交 / 该忽略」两堆处理完毕，共 5 个提交：

| 提交 | 内容 | 规模 |
|---|---|---|
| `338fffd` | 新增接力开发交接文档 + 4 篇配套文档 + README 同步 | 5 files / +1253 −9 |
| `ba47399` | **Loli3 源码入库**（此前仅存在于工作区，git 无法恢复） | 49 files / +12,335 |
| `566bd3f` | cvi_port_device v4.1.0 + 12-10 的 5 个分析脚本 + 三篇 FINDINGS | 33 files / +4499 −1198 |
| `92df487` | 交接文档补齐实测数据 + `.gitignore` 补 §16/§17 | 见 `git show 92df487` |
| `34040d9` | work/ 下复用脚本入库 + `.gitignore` 补齐 §16–18 | 27 files / +2616 |

`.gitignore` 现共 **18 段**，新增的三段是：

- §16 `dictpen-vm/`、`.analysis/`（24.2GB / 38,619 文件与 47.8MB 分析中间产物）
- §17 `work/loli3-rewrite/ui/{node_modules/,.falcon_/,.falcon_tmp/,*.amr}`、`work/loli3-rewrite/artifacts/`
  —— **`pnpm-lock.yaml` 必须入库**（它把 typescript 钉在 5.6.3）
- §18 `work/*.{png,raw,tmp,bin,txt}`、`work/**/*.png`、`work/_vm_research/`、`work/penosext-build/`

**仍剩 2 项（截至 20:24）**：

1. ` M docs/接力开发交接文档.md` —— 文档本身仍在被持续补写（见 §十·十 的并发说明），提交前需再复核一次。
2. `?? vendor/penosext-aiot-vue-cli/` —— 19.0MB / 155 文件的 `aiot-vue-cli` **嵌套 git 仓库**（`origin` = github.com/penosext/aiot-vue-cli，HEAD `1dee771`，工作区干净）。
   它与 **已入库的 `vendor/aiot-vue-cli/` 逐文件 MD5 完全一致**（155/155 相同），而 `work/loli3-rewrite/ui/package.json` 的 `file:../../../vendor/penosext-aiot-vue-cli` 指向它。
   **处理建议**：改指向已入库的 `vendor/aiot-vue-cli` 并重跑 `pnpm install`，或把它作为 submodule 加入；
   **不要把 19MB 二进制再复制一份入库**（会让仓库翻倍）。

---

"""
    if anchor in s:
        s = s.replace(anchor, block + anchor, 1)
    else:
        missed.append('ANCHOR: ' + anchor)

io.open(p, 'w', encoding='utf-8', newline='\n').write(s)
print('len %d -> %d' % (len(orig), len(s)))
print('MISSED:', missed if missed else 'none')
