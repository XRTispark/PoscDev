---
name: qjs-bytecode-atoms
description: 解析、校验并无损编辑有道词典笔 QuickJS 2020-07-05 v1 字节码的 atom 表（定位字符串、判读 qjsc -M 依赖、避开已废弃解析器与预定义原子陷阱）。
---

# QuickJS v1 字节码与 atom 表

> 依据：`docs/v1字节码格式破解成功.md`（2026-12-12 订正版，**以此为准**）、`docs/v1字节码格式反转结果.md`（仅历史，结论已全错）、`docs/qjsc编译链路打通.md`、`tools/analyze/qjs_atoms_v2.py`、`tools/analyze/qjs_strings.py`。
> 下文命令在仓库根 `E:\A CODING\LoliCVi` 执行（Windows，`py -3`）。

## 0. 一句话结论

设备只认 v1 字节码（首字节 `0x01`，`qjsc20200705.exe` 的产物）。v1 文件开头就是可完整读写的 atom 表（明文串），**函数体字节码尚未解析**。改 atom 只能等长/可解析级替换，不能凭空生成新逻辑。

## 1. v1 文件布局

```
u8        version = 0x01                  # BC_VERSION
<LEB128>  atom_count                      # 标准 LEB128
repeat atom_count 次:
    <LEB128> v
    wide = v & 1                          # 显式宽窄位，不用猜
    n    = v >> 1                         # 码元数（wide）/ 字节数（窄）
    数据: wide=0 -> n 字节 latin-1（UTF-8 兼容的 ascii 串）
          wide=1 -> n*2 字节 UTF-16LE
          若 n == 0 -> 空串，不消费任何字节
<函数体字节码>                            # 未解析
```

标准 LEB128 编解码（**数据位 `b & 0x7f`，续位看 `0x80`**）：

```python
def leb(d, i):
    v = 0; s = 0
    while True:
        b = d[i]; i += 1
        v |= (b & 0x7F) << s
        if not (b & 0x80):
            return v, i
        s += 7

def leb_enc(v):
    out = bytearray()
    while True:
        b = v & 0x7F; v >>= 7
        if v:
            out.append(b | 0x80)
        else:
            out.append(b); return bytes(out)
```

两条必须记住的订正（旧文档全错在这）：

1. **数据位是 `b & 0x7f`，不是 `b >> 1`。** 老代码会把 `f3 06` 读成 505 而不是 883。
2. **宽窄是 `v` 的最低位，显式标志，不要靠"是否全可打印 ASCII"猜。** 猜宽窄遇到内嵌 shell 脚本的中文注释必然错位（rp144 atom 226 就是这么崩的）。

自检法（必做）：解析后按记录下来的**原始 wide 位与 raw bytes** 重新编码，要求 `reencode(items) == d[:table_end]` 且 `len == table_end`。`qjs_atoms_v2.py` 的 `reencode()` 就做这个（`n << 1 | wide`）。

## 2. 工具：`tools/analyze/qjs_atoms_v2.py`

```powershell
# 单个 .js.bin / 目录（只收该目录直层的 .js.bin，不递归子目录）/ .amr（zip 内所有 .js.bin）
py -3 tools/analyze/qjs_atoms_v2.py projects/randompic/index.js.bin
py -3 tools/analyze/qjs_atoms_v2.py releases/cvi/pstore-glibc-S.amr
py -3 tools/analyze/qjs_atoms_v2.py .analysis/pstore_1140 -v

# 导出 JSON：{文件名: [atom, …]}，UTF-8，indent=1
py -3 tools/analyze/qjs_atoms_v2.py releases/cvi/pstore-glibc-S.amr --json work/atoms.json
```

- 目标可以是：单个 `.js.bin`、目录（只收目录下直层 `*.js.bin`，不递归子目录）、`.amr`（`zipfile.is_zipfile` 也算）。目标是 `.amr` 时读 zip 里所有 `.js.bin`（名字只取 basename）；zip 里是纯 JS 的包会输出 0 个模块（实测 `releases/apps/hello-js.1.0.0.amr`：`模块 0（OK 0 / FAIL 0 / 跳过 0） atom 合计 0`），不是故障。
- 逐文件输出行：`<名> <字节数> B  count=<N> 表尾=0x<hex> body=<剩余字节> 还原=OK`；末行 `模块 N（OK x / FAIL y / 跳过 z）  atom 合计 M`，全过时再打 `✓ 全部逐字节还原`。
- `-v` 才打印被跳过的文件：`跳过（首字节 0xNN，非 v1 字节码）`（首字节不是 0x01 一律跳过，不计 FAIL）。
- `--json out.json` 写 `{模块 basename: [atoms…]}`；同时还会打印 `写入 …（N 个模块）`。
- 退出码：`0` 全部 OK 且无重编码不一致；`2` 有 FAIL 或有 `还原=MISMATCH`；不给参数只打印 docstring 返回 1。
- 也可当库用：`from qjs_atoms_v2 import parse_items, reencode, leb, leb_enc`；`parse_items(d)` 返回 `[(text, wide, raw), …], table_end, count`；`parse(d)` 是兼容旧接口，返回 `(atoms, end, 'OK'|'FAIL:…', count)`。

实测参考值（可当回归基准）：

| 样本 | 字节数 | count | 表尾 | 说明 |
|---|---|---|---|---|
| s1140 | 1,140 | 39 | 0x16d | PenBili app.js |
| s1395 | 1,395 | 48 | 0x1ff | |
| rp144（v1.4.4） | 49,533 | 883 | 0x355d | 订正前被错读成 505 |
| rp179（v1.7.9） | 37,924 | 771 | 0x1fa0 | 订正前 449 |
| minesweeper | 18,422 | 430 | 0x1121 | |
| loli 2.1.20 app.js | 11,829 | 236 | 0xc22 | |
| loli 2.1.20 index.js | 20,371 | 298 | 0x8cf | |
| pstore 48 模块 | — | 合计 16,215 | — | `pstore-glibc-S.amr`，48/48 还原 OK |
| randompic index.js.bin | 71,817 | 1,294 | 0x37ec | body=57501；实测输出 |
| 全仓取证 | 5,901 个 .js.bin | 5,882 还原 OK | — | 合计 2,863,653 个 atom；19 个失败是明文 JS 或 ver=2，属预期 |

## 3. 已废弃的 `qjs_atoms_v1.py`（别再引入）

`tools/analyze/qjs_atoms_v1.py` 的两处 bug 让它产出「看起来自洽但全错」的结果：

- 用 `b >> 1` 取 LEB 数据位（正确处理 `b & 0x7f`）；
- 用「这段字节是否全可打印 ASCII」猜宽窄，并带 memo 回溯凑 count。

后果：s1140/s1393/s1395/minesweeper/rp179 的 atom 数被算成 19/23/24/215/449，正确是 39/47/48/430/771。同批遗留产物：`work/atoms_rp179.txt` 只有 449 条（应为 771，旧解析导出，别用）；`work/harmony_8001793430496591/atoms_v2.json` 名字带 v2 但实为 883 条的正确结果（命名遗留，内容可用）。`work/atoms_rp179.txt` 这种旧数字不可作为验证基准。新代码一律用 `qjs_atoms_v2.py`（或 `work/_an38.py` 的 `leb_std/parse_std/encode` 逻辑）。

## 4. 无损改 atom（目前唯一可行的字节码级改造）

```python
import sys
sys.path.insert(0, 'tools/analyze')
from qjs_atoms_v2 import parse_items, reencode, leb_enc

p = 'app.js.bin'
d = open(p, 'rb').read()
items, end, count = parse_items(d)
assert reencode(items) == d[:end]

# 例：等长替换（长度变了要同时改 LEB 头，必须重新编码）
new_items = [(t.replace('oldHost', 'newHost'), w, r.replace(b'oldHost', b'newHost')) for t, w, r in items]
out = reencode(new_items) + d[end:]
open(p, 'wb').write(out)
```

- `reencode` 只重建「version + count + atom 表」，函数体原样拼回。
- 只改字符串内容（等长替换）是低风险的；**改不了逻辑结构**（不能新增调用、不能换页面）。
- 改长度必须走 `reencode`（它会用 `len(raw)` 重算 `(n << 1) | wide`），手拼必错。
- 改完用 `qjs_atoms_v2.py` 复核：`还原=OK`，并且表尾之后的 body 字节数不变。
- 在 `.amr` 里改了 `*.js.bin` 后，要同步改 `manifest.json` 的 `cert` 里该条目的 `size` 与 `md5`（见 `amr-package-inspect` 技能）。

## 5. 宽窄串举例与判读

```
01 f3 06 0c  "app.js"  06  "App"  08 "Page"  0e "__pages" …
```

- `01` = version；`f3 06` = count 883；`0c` = v → wide=0, n=6 → 读 6 字节 `app.js`。
- `0x25` = 37 → wide=1, n=18 → 读 36 字节 UTF-16LE → `随机 Pixiv 插画（含作品信息）`。
- n=0 的项是空串，不占数据字节（编码 `v=0` 或 `v=1`）。写回时保持原 wide 位即可。

## 6. qjsc `-M` 与 atom 表里的 external

- 静态 `import bridge from 'bridge'` 必须用 `qjsc -M bridge` 编译，否则运行时报 `ReferenceError: could not load module filename 'bridge'`。
- `-M` 的效果在字节码里可见：atom 表出现模块名 `bridge`（`-M` 依赖被记录为 external，框架加载时再注入）。
- 只有直接 `import` 的模块理论上需要 `-M`；但被 import 的模块递归解析依赖，所以**整条链每个模块都要带 `-M bridge`**（build 里的 `ALL_EXTERNALS` 就是这个意思）。
- `-M` 可重复，不能逗号分隔；只对源码里确实 import 的模块放行（缺失时 qjsc rc=1 报 `could not load module filename 'aaa'`）。
- 静态 `import g from 'global'` 必须 `-M global`；动态 `import('global')` 不需要（实测静态 74 B/需 -M，动态 138 B/有无 -M 一样）。`-M global` 的 bin，atom 表第 4 位是 `globalModule`。
- 编译基础命令（`-m` 必须，否则 atom 表没有 `app.js` 模块名；cwd 切到源文件目录，用相对路径）：

```powershell
qjsc20200705.exe -m -M bridge -N qjsc_index -o app.c -c app.js
py -3 tools/analyze/extract_qjsc_array.py app.c app.js.bin
```

## 7. 预定义原子陷阱（判读必读）

`global` 与 `globalThis` 都是 QuickJS **预定义原子**，`qjsc` 不把它们写进 atom 表。同类的还有：
`null` / `false` / `true` / `if` / `else` / `return` / `undefined` / `this` / `arguments` / `eval` / `length` / `name` / `prototype` / `constructor` / `get` / `set` / `valueOf` / `toString` / `join`。
只有 `test` 这类普通标识符会留在 atom 表里。

所以：

- **在 `.js.bin` 里搜不到 `global` 字符串，不能作为「没引用 global」的证据。** 要证明引用，看源码、看 `-M` 后的 `globalModule` 原子（第 4 位）或真机日志（`global=[…,textEditFinished,…]`）。
- 同理，atom 表里没有 `require`/`setTimeout` 之类不代表没调用；反查应结合 `qjs_strings.py` 的粗提取 + 源码。
- 带 `-M bridge` 的真实 atom 表头（`projects/randompic/index.js.bin` 实测）：`01 8e 0a 10 "index.js" 0c "bridge" 0e "PageRes" 10 "BasePage" 12 "PageIndex" …` —— `8e 0a` 是 count 1294，模块名 `index.js` 与 `bridge` 排在前两位；`globalModule` 也在它的 atom 里（见 `qjs_atoms_v2` 输出）。实际字节以你的编译产物为准，别拿示例值当断言。

## 8. 版本问题：v2 不可用，改首字节没用

| 场景 | 首字节 | 设备/工具表现 |
|---|---|---|
| `qjsc20200705.exe`（`vendor/aiot-qjsc/`）产物 | `0x01` | 正常；v1 格式 |
| `vendor/quickjs-win64` 的 qjsc / 上游新版 | `0x02` | `SyntaxError: invalid version (2 expected=1)`；`qjs_atoms_v2.py` 直接跳过（`首字节 0x02，非 v1 字节码`） |
| 明文 JS 塞进 `.js.bin` | `0x2f`（`/`）等 | `SyntaxError: invalid version (47 expected=1)`（47=0x2f）；`cvi_port_tool_v2.amr` 等历史包如此 |
| 手改 `0x02 → 0x01` | `0x01` | 仍崩：`invalid atom index`（函数体是 v2 的，atom 表/体都对不上）；**必须真编译** |

仓内扫到的 `app.js.bin` 首字节非 0x01 的 20 处，来自 `projects/browser-miniapp/`（0x02，早期 v2）与 `projects/cvi_port_app/`（0x2f，纯 JS 源）以及历史 `browser-miniapp.1.0.0.amr`（0x02）。看到这些先别当 v1 解析。

## 9. 辅助工具：`qjs_strings.py`

严格 atom 解析不适用（或只想快速扫字符串）时用：

```powershell
py -3 tools/analyze/qjs_strings.py projects/randompic/index.js.bin work/strings.txt
```

输出：文件大小 / ASCII 串数 / UTF-16 串数 / 去重合并后条数 / 已写出；文件每行 `0x000349\tPixiv`（offset + 串）。
实测 `projects/randompic/index.js.bin`：1395 条 ASCII、106 条 UTF-16、合并去重后 1240 条。

注意：它不依赖严格 atom 解析、对任何版本都能跑，所以结果是**近似**的；`extract_utf16()` 的实现有缺陷（循环边界与解码方式），UTF-16 中文可能截断/乱码。**要精确 atom 一律用 `qjs_atoms_v2.py`**，`qjs_strings.py` 只用于粗扫关键词、找偏移。

另：`tools/analyze/analyze_external_amr.py` 的 `bc_probe()` 用的是旧的「NUL 分隔」假设，输出只可作占位，不可当 atom 结论。

## 10. 坑表

| 现象 | 原因 | 处理 |
|---|---|---|
| `count` 读出来偏小 / 表尾对不上 | 用了 `b >> 1` 或猜宽窄 | 换 `qjs_atoms_v2.py`（`b & 0x7f` + 显式 wide 位） |
| atom 226 附近错位 | 靠「全可打印 ASCII」猜宽窄，遇中文/注释崩 | 用显式 `v & 1` |
| `FAIL version=0x02（不是 v1 字节码）` | 上游 qjsc 产 v2 或明文 JS | 用 `vendor/aiot-qjsc/qjsc20200705.exe` 重编 |
| 手改 0x02→0x01 后设备 `invalid atom index` | 只改了版本字节，体不是 v1 | 真编译，别手改版本号 |
| 搜不到 `global` 字符串但确实用了 | QuickJS 预定义原子不入表 | 看 `-M global` / `globalModule` / 源码；别用字符串搜索下结论 |
| `import bridge` 运行时报 `could not load module filename 'bridge'` | 编译缺 `-M bridge` | 编译加 `-M bridge`；被 import 的模块整链都要带 |
| `-M bridge,global` 无效 | `-M` 不能逗号分隔 | 写成 `-M bridge -M global` |
| `.amr` 上跑 `qjs_atoms_v2.py` 输出 0 个模块 | 包是纯 JS（无 `.js.bin`） | 正常，改用源码或 `qjs_strings.py` |
| `--json` 写出的文件被覆盖 | 同名输出 | 先确认路径，别覆盖仓库已有 JSON |
| `还原=MISMATCH` | 解析用了错误 wide/长度，或手拼 LEB | 用 `parse_items` 原始 `(text, wide, raw)` 重新 `reencode` |
| 工具退出码 2 但屏幕看起来全过 | 有 FAIL 或 MISMATCH 在末尾 | 看 `模块 N（OK … / FAIL …）` 与 `✗` 行 |

## 11. 待办 / 边界

- atom 表之后是 QuickJS 栈机指令流（~250 个 opcode、常量池、变量表、闭包表、跳转、异常表、嵌套函数），**尚未解析**；想凭空写新函数体等价于写一个 QuickJS 编译器前端，不要尝试手搓。
- 可行路线：源码 → `qjsc20200705 -m` → `.c` → `extract_qjsc_array.py` 提字节 → 打包；或直接打纯 JS 包（27 个官方包证明可行，见 `amr-package-inspect` 技能）。
