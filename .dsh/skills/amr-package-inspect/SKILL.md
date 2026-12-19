---
name: amr-package-inspect
description: 体检、分析并修复有道词典笔 .amr 安装包（ZIP/manifest/cert/JS 字节码/截断损坏/清单核对）。
---

# .amr 包结构分析 / 体检 / 修复

> 依据：`docs/amr包格式规范.md`、`tools/rebuild/amr_lint.py`、`tools/analyze/analyze_external_amr.py`、`.analysis/amr_inventory.tsv`。
> 命令都在仓库根目录 `E:\A CODING\LoliCVi` 执行（Windows，`py -3`）。

## 0. 三条入口命令

```powershell
# 单包体检
py -3 tools/rebuild/amr_lint.py releases/cvi/pstore-glibc-S.amr

# 批量（目录递归收集 .amr/.zip）
py -3 tools/rebuild/amr_lint.py releases/apps

# 只看总结（不打印逐包行）
py -3 tools/rebuild/amr_lint.py --stats pstoredownload
```

`amr_lint.py` 退出码：`0` 全过（或没有收集到任何包）；`1` 有 FAIL；不带参数时打印 docstring 并返回 `2`。
`--stats` 只是抑制逐包输出，末尾仍只打印 `N/M 通过`，**不会**打印字段分布（尽管它的 docstring 这么写）。

`amr_lint.py` 逐包输出行与字段：

```
[OK  ] browser-miniapp-js.3.0.0.amr                   2786607 B  cert=5    js=0
[FAIL] xxx.amr                                              0 B  cert=0    js=0
        ✗ 不是 zip
        ! 未受签文件: app_icon.png
```

`lint(path)` 返回 `{ok, errors[], warnings[], info{}}`，`info` 只有 `files`、`bytes`、`appName`、`version`、`appid`、`cert`、`jsbin` 这些键（从 `z.namelist()` 与 manifest 现算，不来自缓存）。脚本也能当库用：`from amr_lint import lint`。

## 1. .amr = 标准 ZIP

| 项 | 约定 | 证据/说明 |
|---|---|---|
| 压缩 | deflate | 官方包与自建包一致，`PK\x03\x04\x14\x00\x08\x08`（bit 3 = 流式） |
| 路径分隔符 | `/` | 出现 `\` 会被 lint 报 `zip 内路径含反斜杠` |
| 条目顺序 | `manifest.json` 放第一个 | 打包约定；lint 不校验顺序 |
| manifest 编码 | UTF-8，**不带 BOM** | lint 用严格 `utf-8` 解码，带 BOM 会 `manifest.json 解析失败`；`pstoredownload` 101 个包实测 0 个 BOM。自己读别人包用 `utf-8-sig` 更稳 |
| 目录条目 | 不作为普通文件 | 统计 cert 覆盖时 `names` 里目录项按字符串处理，注意过滤 |

用 `zipfile` 就能读。快速看包内布局：

```python
import zipfile
z = zipfile.ZipFile('in.amr')
for n in z.namelist():
    print(z.getinfo(n).file_size, n)
```

## 2. manifest.json 字段

```jsonc
{
  "appName":  "学习计划",                 // 必填
  "version":  "1.2.4",                   // 必填（字符串）
  "appid":    "8001782559140681",        // 必填（字符串，别写成整数）
  "icon":     "icon.png",                // 可选，包内图片路径
  "quickjs":  {"version": "20200705", "bigNum": false},   // 可选，可缺省/null
  "props":    { ... },                   // 可选
  "meta":     {"otaVersion": "1.3.5"},   // 可选
  "single-js-bundle": true,              // 可选，单文件 app.js 时用
  "cert":     {"app.js.bin": {"size": 3495, "md5": "c7962d80…"}}   // 必填
}
```

`lint` 认定的顶层键只有这 9 个（多出来的键 → warning `未知顶层字段`）：

`appName` `version` `appid` `icon` `quickjs` `props` `meta` `single-js-bundle` `cert`

官方 99 包实测分布：`appName/version/appid/cert` 99/99；`icon` 97/99（2 个包的 icon 指向文件不存在，设备侧容错，lint 只 warning）；`quickjs` 95/99（4 个老包为 null/缺失，**不是必填**）；`props` 22/99；`meta` 4/99；`single-js-bundle` 1/99。

## 3. props 与 addDesktop

`props` 允许的 9 个键（22 个官方包的实际并集）：

```
supportUnInstall  addDesktop  Preload  Bootup  desc
supportCleanUp    cleanUpThreshold  hidden  showInList
```

- `addDesktop` 是「平台 → 布尔」对象。文档说它是 32 键，实测：21 个官方包的 `addDesktop` 并集有 **69 个键**（36 个 `*_platform` + 33 个裸平台名）；任务给出的 32 键清单是 `*_platform` 的子集，还缺 `olive_platform`、`p6_platform`、`s6_platform`、`s6pro_platform`、`s61_platform`、`s62_platform` 等。完整 `*_platform` 36 键：
  `almond_platform` `apollo_platform` `cherry_platform` `coco_platform` `d2_platform` `d3_platform` `exam_platform` `hermes_platform` `hermes_plus_platform` `kiwi_platform` `mango_platform` `melon_platform` `olive_platform` `orange_platform` `p6_platform` `peach_platform` `pear_platform` `pineapple_platform` `plum_platform` `popcorn_platform` `x3s_platform` `y02_1_platform` `y02_platform` `y03_platform` `y05_platform` `y06_platform` `y07_platform` `y08_platform` `y09_platform` `y09p_platform` `y11_platform` `y24_platform` `s6_platform` `s6pro_platform` `s61_platform` `s62_platform`
- 实际官方包并集更宽：还出现裸平台名（`almond`/`mango`/`default`/`pineapple`…）。**lint 不深入校验 addDesktop 的键**，只校验 props 顶层键名。
- `Bootup: ["index"]` = 开机自启页（6 个包）；`Preload` 实测全为 `false`。
- 写 `props` 时只用上表 9 个顶层键；参考：`browser-miniapp.8.2.0` 用 `props:{}`，`randompic.1.0.0` 等用全平台 true 的 `addDesktop`，`loli3` 等三个包干脆没有 `props` 键。

## 4. cert 口径（最容易踩坑）

`cert` 是「相对路径 → {size, md5}」的逐文件清单：

```json
"app.js.bin": {"size": 3495, "md5": "c7962d809d862c6a1a2b8e810da1501c"}
```

lint 对 cert 做的事：

1. 每个 cert 条目必须是包内存在的文件，否则 error `cert 列了不存在的文件`。
2. 条目必须有 `size` 与 `md5` 两个键，否则 `cert 条目格式错`。
3. 实际字节数必须等于 `size`（`size 不符 路径: 实际 N / 声明 M`），md5 必须相等（`md5 不符: 路径`）。
4. `manifest.json` 自身不进 cert（官方包都如此）。
5. 包内文件不在 cert 里 → **warning** `未受签文件: 路径`，不算 FAIL。

两个容易混淆的口径，以 lint 为准：

- 「99 个官方包 cert 与文件 100% 一致」指的是 **cert 里列出的每个条目都 size+md5 对得上**（6691 个受签文件）。
- 同时官方包里**并非每个文件都受签**：`pstoredownload` 的 101 个包里有 88 个带未受签的额外文件，主要是 `app_icon.png`(43)、`icon.png`(30)、`ios_icon.png`(4) 等图片；PStore 自己的包就是 95 个受签文件 + 未受签的 `icon.png`。这些只会得到 lint 的 warning（属正常，别当错误修）。

**真正的硬约束**：改了任何被 cert 收录的文件（哪怕一个字节），必须同步改该项的 `size` 与 `md5`，否则设备安装失败；改动后重新算：

```python
import json, zipfile, hashlib
z = zipfile.ZipFile('in.amr')
m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
b = open('new_app.js.bin', 'rb').read()
m['cert']['app.js.bin'] = {'size': len(b), 'md5': hashlib.md5(b).hexdigest()}
```

## 5. JS 字节码：0x01 与纯 JS 包

lint 逐个检查 `.js.bin` 的**第一个字节**，不是 `0x01` 就报：

```
app.js.bin 首字节 02（设备要 0x01，需用 qjsc20200705 编译）
```

判断与现状：

- **0x01** = 设备认的 QuickJS 2020-07-05 v1 字节码（`qjsc20200705.exe -m` 的产物）。结构见 `qjs-bytecode-atoms` 技能。
- **0x02** = 上游 `vendor/quickjs-win64` 的 qjsc 产的 v2 字节码，设备不认；不是改个字节就能用（只把 0x02 改 0x01 会 `invalid atom index`）。
- **0x2f** = 纯 JS 源码直接塞进 `.js.bin` 的历史包里出现过（`cvi_port_tool_v2.amr` 等），不是合法 v1 字节码，lint 会按首字节报错。
- 纯 JS 包：官方 99 包里 27 个直接用纯文本 `app.js`（没有 `.js.bin`），也合法；剩下 72 个包用 `.js.bin`。`amr_lint.py` 对没有 `.js.bin` 的包不报错。新项目也可以直接打纯 JS 包（绕开 qjsc 整条链）。
- `single-js-bundle: true` 只在万不得已时用（官方 99 个里仅 1 个），它改变 `__loadModuleDefault` 的加载路径。

## 6. 截断 ZIP：检测与修复

典型症状：`zipfile.is_zipfile` 为 `False`，`ZipFile()` 抛 `BadZipFile: File is not a zip file`，但文件头是正常的 `50 4b 03 04`；lint 只报 `不是 zip`（且输出行字节数显示 0）。

**EOCD 检测**（文件尾 64KB 内找 `PK\x05\x06`，找不到即截断）：

```python
import os
p = 'loli_v1.12.103.amr'
size = os.path.getsize(p)
with open(p, 'rb') as f:
    f.seek(max(0, size - 65536)); tail = f.read()
print('EOCD 存在:', tail.rfind(b'PK\x05\x06') >= 0)
```

**提取**：7-Zip 能从 Local File Header 恢复出大部分文件。

```powershell
& 'C:\Program Files\7-Zip\7z.exe' x 'loli_v1.12.103.amr' -o'v112103_extracted' -y
```

实测在本机 7-Zip 26.05 上：

- 老文档写的修复命令 `7z.exe r <amr>` **不可用**：`7z r` 直接报 `exit 7  Command Line Error: Unsupported command: r`。没有 `r` 这个子命令（26.05 的命令表只有 a/b/d/e/h/i/l/rn/t/u/x）。
- `7z x` 能提取，但会以 `exit 2` 结束，并输出 `ERROR: Data Error : rime\packages\…zip` —— 被截断的最后一个文件不完整，属预期。

**提取后重建**（不能直接拿提取目录当包）：

1. 用 `manifest.json` 的 `cert` 遍历，逐个检查提取文件是否存在、字节数是否等于 `size`、md5 是否相等（`tools/rebuild/rebuild_1143_trunc.py` 就是这套流程）。
2. 缺失/大小不符/解压失败的条目从 `cert` 中删掉；**关键文件（.so、核心 JS 模块）被删会导致对应功能不可用**，只有许可证文本、输入法数据包这类非核心文件可删。
3. 用提取目录按 cert 顺序重打 zip：`manifest.json` 放第一个、`ZIP_DEFLATED`、路径用 `/`。
4. 重打后 `py -3 tools/rebuild/amr_lint.py <out.amr>` 必须全过。

仓库里已有 4 个截断包（也计入下面清单的 155 个）：`releases/x7p/loli_v1.12.103.amr`、`releases/x7p/loli_v1.12.136.amr`、`releases/x7p/loli_v1.14.3.amr`、`releases/cvi/8001779591038449.amr`。

## 7. 清单 `.analysis/amr_inventory.tsv`

- 位置：仓库根 `.analysis/amr_inventory.tsv`；**156 行** = 表头 + 155 个包。
- 列（tab 分隔，UTF-8）：`path  appid  version  appName  bytes  entries  md5`；实测最后一行是 `releases/x7p/pstore-rk-1.15.amr  8001782559140681  1.1.15  学习计划  2073214  94  5824136999fe277d4bc1e981bdc4853c`。
- 分布：`releases/apps` 60、`releases/cvi` 50、`releases/port` 23、`releases/x7p` 22。
- 读它用 UTF-8（PowerShell 默认编码会显示乱码，`Get-Content -Encoding UTF8` 或 Python 读）；不要用 `Select-String` 在 GBK 控制台里按中文名过滤。
- 用清单找包，用 `amr_lint` 做最终判定；清单里的 `entries` 是 zip 条目数，不含校验。

## 8. `analyze_external_amr.py` 的定位

- 顶部硬编码 `TARGETS`（两个外部包）、`OUT = work/amr_diff_analysis.txt`、`BASELINE`、`KNOWN_SO`；**不接受命令行参数**，跑起来就固定读写这些路径，换包要先改脚本顶部。
- 输出：zip 完整性/EOCD、manifest 字段、cert 缺失/大小/md5 分类计数、未记 cert 条目、`.so` 的 ELF 头（ARM=40、AArch64=183）与 md5、模块注册表扫描、`.js.bin` 统计，最后两包横向对比。
- 它的 `bc_probe()` 仍是旧假设（把 atom 表当 NUL 分隔的路径串），**不能拿来解析 atom**；要 atom 请用 `tools/analyze/qjs_atoms_v2.py`（见 `qjs-bytecode-atoms` 技能）。

## 9. 坑表

| 现象 | 原因 | 处理 |
|---|---|---|
| `[FAIL] … 0 B cert=0 js=0` + `✗ 不是 zip` | 截断 ZIP（无 EOCD），或根本不是 zip | 按 §6 检测 EOCD，7z 提取后重建 |
| `manifest.json 解析失败` | JSON 写坏，或 `manifest.json` 带 UTF-8 BOM（lint 用严格 utf-8） | 用 `json.dumps(..., ensure_ascii=False)` 写出，别加 BOM |
| `size 不符 xxx` / `md5 不符: xxx` | 改了文件没同步 cert；或 cert 写了错的 size | 重算该条目的 `size` 与 `md5` |
| `未受签文件: app_icon.png` | 图片类文件常不在 cert 里（官方包也如此） | 仅 warning，可忽略；只关注 errors |
| `zip 内路径含反斜杠` | 用 `os.path.join` 在 Windows 拼出了 `\` | 打包前把路径统一成 `/` |
| `首字节 02（设备要 0x01…）` | 用了 `vendor/quickjs-win64` 的 qjsc（v2） | 换 `vendor/aiot-qjsc/qjsc20200705.exe`；或改打纯 JS 包 |
| `icon 指向不存在的文件` | icon 字段写了但包里没这个文件 | warning；官方也有 2/99，可修可不修 |
| `未知顶层字段` / `未知 props 键` | 拼错键名或用了规范外字段 | 对照 §2/§3 的键表；设备未必报错，但先对齐规范 |
| `--stats` 没看到分布 | 它只打印 `N/M 通过` | 要分布自己写脚本统计 `info` 字段 |
| 传给 `amr_lint` 目录没结果 | `collect()` 只收 `.amr` 与 `.zip` | 确认后缀，或直接传单个文件 |
