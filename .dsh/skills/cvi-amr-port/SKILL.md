---
name: cvi-amr-port
description: 把 X7P（RK-GST）的 .amr 小程序移植到 S6P（CVI/ARM32），含 .so 选型、cvi_port.py 与 cvi_ime_fix.py 用法、输入法修复、安装验收。
---

# CVI AMR 移植（X7P → S6P）

把为有道词典笔 **X7P（RK-GST / ARM64）** 编译的 `.amr` miniapp 移植到 **S6P（CVI cv182x / ARMv7，Buildroot）** 上运行。
依据：`docs/CVI移植通用指南.md`、`docs/输入法修复说明.md`、`docs/接力开发交接文档.md`（§一、§2.3、§5.4）与工具源码。

## 什么时候用

- 用户说「把这个 .amr 移植/转换成 CVI 版」「让 xxx 支持 S6P」「修 xxx 的输入法」。
- 拿到一个 X7P 的 `.amr`，需要在 S6P 上安装、启动、验收。

## 三条战线（先选路，别混用）

| 战线 | 思路 | 状态 |
|---|---|---|
| **A. 移植（改 .so）** | 把包内 AArch64 的 `libjsapi_bridge.so` 换成 CVI 版 ARM32 库，重算 cert、重打包 | ✅ 成熟，工具在 `projects/cvi_port_tool/` 与 `projects/CVI移植工具/` |
| **B. 重写（官方 SDK）** | 用 `aiot-vue-cli` + falcon + Vue 3 重写页面，Windows 上直接产出合法 armv7 包 | ✅ 构建已通；16 页可构建，但 13 页只是占位 |
| **C. 设备端工具** | 把移植工具做成 miniapp 跑在笔上 | ⛔ 已被设备权限判死（无 shell / 文件系统），没有路线 C |

为什么必须有 B：原 Loli 包是 **Framelab 架构**（页面手工 build display list 交给 `loli-frame-lab`，静态 AArch64 PIE + 内嵌 SDL2 + 硬编码 `/dev/dri/card0` + KMSDRM），而 S6P 是 armv7l / framebuffer / 无 DRM / 无 EGL-GLES，**原生二进制移植率为 0**；只有 JS 层可救，救法是用设备自带的 falcon 渲染重写。

`.amr` 本质是标准 ZIP，`manifest.json` 的 `cert` 记录每个文件的 `size` + `md5`。

## 前置条件：.so 选型（唯一硬前置）

`.gitignore` 排除了 `*.so`，换机器必须自备。路径都在仓库 `libs/`：

| 文件 | 大小(B) | MD5 | 模块名 | 说明 |
|---|---|---|---|---|
| `installed_cvi_original.so` | 9,477,652 | `0bc8ebefa1202e48df374217995d1a12` | `RimeIme` | 原版 CVI 库，cvi_port.py 的唯一默认库 |
| `installed_cvi_spell.so` | 9,477,652 | `55c1e593fa371ee4735d10facb917c56` | `Spell` | 修复版，**只改 7 字节**，⭐ 首选 |
| `installed_cvi_v2089.so` | 10,366,516 | `dfe6c865ef4614712eb0967125b4c722` | `RimeIme` | 官方 loli v2.0.89（appid 8001687764241341）提取版，包内库名为 `libjsapi_bridge_384306770.so`；注册表偏移仍 `0x513544` |
| `installed_loli_ported.so` | 2,326,732 | `e74a52adddc1fd116b6fbd65d609a781` | `Spell` | 2.2MB 精简版，**缺完整网络栈，不要用于联网应用** |

选型规则：

1. 联网应用（loli、浏览器、论坛客户端）→ 用 **9.4MB 完整库**；优先 `installed_cvi_spell.so`（JS 侧 `require("Spell")` 直接对得上，无需修输入法）。
2. 只有 `installed_cvi_original.so` 时 → 移植后必须跑一次 `cvi_ime_fix.py`，否则输入法全灭（见下节）。
3. 包来自 loli v2.0.89 及之后、必须保留新能力 → 用 `installed_cvi_v2089.so`，同样要过输入法修复；注意现有工具**没有**把它纳入可选库，需手工替换（见「已知缺陷」）。
4. 任何情况下不要拿 2.2MB 精简版去跑需要联网的包：它缺完整网络栈，症状是「装得上、能开、网络全挂」。

## 两种 ZIP 模式

| 模式 | 判据 | 处理 |
|---|---|---|
| 标准模式 | `zipfile` 能打开，所有 cert 文件 size+md5 全过 | 直接按原条目顺序重写 ZIP，只换 `.so` 和 `manifest.json` |
| 截断模式 | `BadZipFile` 或部分 cert 文件缺失/不完整（无 EOCD） | 用 7-Zip 从 Local File Header 恢复，移除缺失文件的 cert 条目，再重建 |
| 已知截断样本 | `releases/x7p/loli_v1.12.103.amr`、`loli_v1.12.136.amr`、`loli_v1.14.3.amr`、`releases/cvi/8001779591038449.amr` | 先 `7z.exe r` 修复或重新下载，不要直接当移植输入 |

7-Zip 路径：`C:\Program Files\7-Zip\7z.exe`（7-Zip 26.05）。截断模式提取：`7z.exe x in.amr -o<dir> -y`；rc 0=成功、1=警告（截断也返回 1）、>1 才是错误。

## 快路径：`projects/cvi_port_tool/cvi_port.py`

**只支持 `libs/installed_cvi_original.so`**（`load_cvi_so()` 按固定 size 9477652 + MD5 `0bc8ebef…` 校验，找不到直接报「未找到 libs/installed_cvi_original.so」）。它把 `.so` 视为 `libs/libjsapi_bridge.so`。

```powershell
# 1) 先分析：appName/appid/version/文件数/cert 数/.so 架构/大小/MD5/原生库数/ZIP 是否完整/可移植性
python projects/cvi_port_tool/cvi_port.py --analyze "path\to\app.amr"

# 2) 移植：默认输出 <base>_cvi.amr（basename 已含 cvi 则 <base>_out.amr）
python projects/cvi_port_tool/cvi_port.py "path\to\app.amr"
python projects/cvi_port_tool/cvi_port.py "path\to\app.amr" "path\to\app_cvi.amr"

# 3) 图形界面 / 无参数交互模式（无 tkinter 时自动退化）
python projects/cvi_port_tool/cvi_port.py --gui
python projects/cvi_port_tool/cvi_port.py
```

工具行为（源码核实）：

- 模式判定：cert 全过 → `ZIP 完整性: 全部通过 (标准模式)`；否则 → 截断模式（自动调 7-Zip，输出目录下临时用 `_temp_extract`，结束清理）。
- 标准模式：保留原条目顺序，只替换 `.so` 与 `manifest.json`，`manifest['cert']['libs/libjsapi_bridge.so']` 更新为 `{size, md5}`。
- 截断模式：`del cert[缺失文件]`，`manifest.json` 先写入，再按 7z 提取目录重建。
- 移植后自检：`.so` 大小与 MD5 等于输入 CVI 库、ELF `ei_class == 1`（ARM32）、manifest 中 `.so` 一致、全部 cert 文件通过；失败返回 `❌ 移植失败: <原因>`（如 `.so 验证失败`、`.so 架构错误: 64-bit`、`manifest 中 .so 校验信息不匹配`、`N 个文件校验失败`）。
- `ZIP 完整` 输出为 `是`/`否 (截断)`；`可移植性` 为 `是`/`否` 并给出原因。

**已知缺陷（照抄避坑）**：

1. `analyze_amr` 只扫 `libs/*.so`，会漏检 `assets/runtime/loli-frame-lab`（4.2MB AArch64 PIE）与 `loli-frame-gpu`，对这类包**误报「可移植」** → 人工补一次全包 ELF 扫描。
2. `cvi_port.py --help` 不支持，会被当文件名报 `错误: 文件不存在: --help`（没有 argparse）。
3. `installed_cvi_v2089.so` 未纳入工具的可选库列表，要手工替换（改 `load_cvi_so` 的期望值，或直接用下面的手工模板）。
4. 写包只做「替换 + cert 同步」，**不会**帮你补 `manifest.props`；缺 `props` 会导致桌面点击进入即黑屏（`miniapp_cli start` 不受影响）。

## 输入法修复：`projects/CVI移植工具/cvi_ime_fix.py`

**根因（一句话）**：CVI 版 `libjsapi_bridge.so` 注册的原生模块名是 **`RimeIme`**，而 loli 全系 JS 都用 **`require("Spell")`** 取它；名字对不上 → 拿到 `undefined` → 键盘走兜底分支（JS 里就写着「找不到 Spell」「bridge_unavailable」）。

**修复**：把 `.so` 里的 `RimeIme\0`（8 字节）就地改成 `Spell\0\0\0`（8 字节等长），**只改 7 个字节**，文件大小/符号表/代码段不变，JS 一个字节都不用动。所以对 1.12.106 ~ 2.0.41 乃至官方 2.0.89 的 10.3MB 库同样有效。

```powershell
# 直接修 .amr：默认输出 <base>_imefix.amr
python "projects\CVI移植工具\cvi_ime_fix.py" "releases\cvi\loli_v1.17.10_cvi.amr"
python "projects\CVI移植工具\cvi_ime_fix.py" "in.amr" "out_imefix.amr"

# 直接修库文件：默认输出 <src>_spell.so，可显式给输出
python "projects\CVI移植工具\cvi_ime_fix.py" --so libs\installed_cvi_original.so
```

源码安全阀（别绕开）：

- 只认 `SO_KEY = 'libs/libjsapi_bridge.so'`；包内没有该条目 → `包里没有 libs/libjsapi_bridge.so`；不是 ELF → `原生库不是 ELF 文件`。
- 全文件找 `\0RimeIme\0`；**多于 1 处直接停**（`发现 N 处 'RimeIme'，请人工确认后再改`）。
- 校验名字后面 40 字节内必须是 `start\0|getStatus\0|createSession\0`（方法表），否则判定为普通文本、不修改。
- 只更新 `manifest['cert'][SO_KEY]`，其余条目原样复制；改完重开校验全部 cert、并确认 `.js.bin` 与其他文件「完全未改动」。

已排除的其它可能（别再试）：rime 资源下载/解包（URL、本地路径、文件名一致，有 size/sha256 校验）、ARM32 移植失败（同一份 9.4MB 库在 `bixia-qq-cvi` 上用 `RimeIme` 输入法正常）、库缺 rime 引擎（库内含完整 librime 1.16.1）。决定性对照：同一份 9.4MB 库，JS 要 `RimeIme` 正常、要 `Spell` 失效 → 问题只在名字配对。

## 可移植性判断

**可移植**：使用 `libs/libjsapi_bridge.so` 作为原生桥接的应用（LoliCVi 系列 appid 8001687764241341，及任何同构应用）。

**不可移植（直接向用户说明原因并写清需要什么）**：

- 使用 `libjsapi_cloudbrowser.so`（云浏览器专用库）。
- 使用 `libjsapi_browser.so`（WPE 浏览器引擎）。
- 依赖 `DeviceIdentity` 模块，而 CVI 版 `.so` 没有该模块 → 要对应应用的 CVI 原版 `.so`。
- 全 ARM64 原生库（完整 WebKit / GStreamer / Mali GPU 驱动等）。
- 包内带 `assets/runtime/loli-frame-lab` 这类 AArch64 PIE（Framelab 渲染）→ 走战线 B 重写。

## 手工模板：改任何文件后必须同步 cert

```python
import zipfile, json, hashlib

src, dst = 'in.amr', 'out.amr'
SO_KEY = 'libs/libjsapi_bridge.so'
cvi = open(r'libs\installed_cvi_spell.so', 'rb').read()   # 或 original / v2089
cvi_md5 = hashlib.md5(cvi).hexdigest()

zin = zipfile.ZipFile(src)
m = json.loads(zin.read('manifest.json').decode('utf-8-sig'))   # 读用 utf-8-sig（可能有 BOM）
m['cert'][SO_KEY] = {'size': len(cvi), 'md5': cvi_md5}         # 动了哪个文件就同步哪个键
new_manifest = json.dumps(m, indent=2, ensure_ascii=False)     # 写用 utf-8

with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED) as zout:
    for item in zin.infolist():
        if item.filename == SO_KEY:
            zout.writestr(item.filename, cvi)
        elif item.filename == 'manifest.json':
            zout.writestr(item.filename, new_manifest)
        else:
            zout.writestr(item, zin.read(item.filename))
```

要点：`manifest.json` 自身与 `app_icon.png` **不计入 cert**（工具链行为）；只要改了 cert 里有的文件，就同步该键的 size+md5，否则安装报 `install failed: 2`。

## 安装

```bash
# 推包（路径用 /tmp，别写 / 或 /userdisk，已满）
adb push out_cvi.amr /tmp/tool_install.amr

# 安装（必须设 LD_LIBRARY_PATH）
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/tool_install.amr"

# 启动（<appid> <模块名>，不带 --）
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli start 8001687764241341"
```

已运行的应用**不会重载**，必须 `uninstall` → `install`。详见技能 `s6p-device-ops`。

## 验收清单（全过才算完成）

- [ ] ZIP 可正常打开（`zipfile.ZipFile(out)` 不抛 `BadZipFile`；`testzip()` 为 `None`）。
- [ ] `libs/libjsapi_bridge.so` 的大小与 MD5 等于所选 CVI 库（9,477,652 / 所选 MD5，或 v2.0.89 的 10,366,516）。
- [ ] `.so` 为 ELF 32-bit LE ARM（`ei_class == 1`，machine `0x28`）。
- [ ] `manifest.json` 中 `cert` 与全部实际文件 size+md5 一致，无缺失条目；条目数、appid、version 与输入一致。
- [ ] 所有 `.js.bin` 首字节 `tag == 0x01`（QuickJS 字节码 ver=1；纯 JS 未走 qjsc 的旧包可能为 `0x2f`，如 `cvi_port_tool_v2.amr`，属例外）。
- [ ] 若用需要 `Spell` 的库：`.so` 模块名已是 `Spell`（或已跑 `cvi_ime_fix.py` 且 `改写 7 个字节`）。
- [ ] 真机安装 `success`，`captureFB` 画面正常，输入法可弹。

## 输出模板

```
移植完成：<out_cvi.amr>

| 项目 | 原始（X7P） | 修改后（CVI） |
|---|---|---|
| .so 大小 | xxx | 9,477,652 |
| .so MD5 | xxx | 0bc8ebefa1202e48df374217995d1a12 |
| .so 架构 | ELF 64-bit | ELF 32-bit ARM |
| 包大小 | xxx | xxx |
| 文件数 / cert 数 | xxx / xxx | xxx / xxx |
| appid / version | xxx | 不变 |

安装：
adb push "<out_cvi.amr>" /tmp/tool_install.amr
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/tool_install.amr"
```

## 坑表

| 症状 | 原因 | 处理 |
|---|---|---|
| 输入法打不开、日志「找不到 Spell」 | `.so` 注册名 `RimeIme` 而 JS 要 `Spell` | `cvi_ime_fix.py <amr>` 或直接用 `installed_cvi_spell.so` |
| `install failed: 2` | cert 校验不过 | 核对 `.so` 的 size/md5 与 `manifest.cert`，以及有没有引用缺失文件 |
| 网络全挂 | 用了 2.2MB 精简版 | 换 9.4MB 完整库 |
| 桌面点击进入黑屏但 `miniapp_cli start` 正常 | manifest 缺 `props` | 补 `props`（如 `props.addDesktop`）后重打包 |
| `analyze` 说可移植，装不上/闪退 | 漏检了 `assets/runtime` 的 AArch64 PIE | 全包 ELF 扫描，转重写战线 |
| `--help` 报文件不存在 | 工具没有 argparse | 直接不带参数看用法或读源码第 770 行 |
| 输入法仍坏但 lib 已是 Spell | 该包 JS 要的是 `RimeIme`（旧包） | 反向确认 JS 的 `require()` 模块名 |
| 改了文件没同步 cert | 安装被拒 | 任何文件改动都要同步 cert 的 size+md5（例外：manifest.json、app_icon.png） |
