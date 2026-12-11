# LoliCVi —— 有道词典笔（X7P / S6P）小程序移植与二次开发

本仓库收集**有道词典笔 LoliCVi 系列小程序**（`.amr` 安装包）的逆向分析成果、CVI 架构移植工具、
输入法修复方案，以及自研的浏览器类小程序与 amr 打包编译器。

核心目标：让原本为 **X7P（RK-GST / ARM64）** 编译的小程序，能在 **S6P（CVI / ARM32）** 上跑起来。

> 📌 **接手开发请先读 [`docs/接力开发交接文档.md`](docs/接力开发交接文档.md)** —— 它覆盖了 2026-11-16 之后的全部进展
> （字节码 v1 格式破解、qjsc 链路、随机图还原、Loli3 重写、笔上 DSH、同步工具链、QEMU 模拟器），
> 并给出产物清单、12-11 的提交收口记录与按优先级排的待办。**本 README 只反映到 11-13，冲突时以交接文档为准。**
>
> 🟢 **当前可构建（2026-12-11 21:19 最终实测；真机尚未验证）**：`cd work/loli3-rewrite/ui && node build-inject.js` → `exit=0`，
> 产出 **147,824 B** / 34 条目 / cert 32 项全过 / 18 个 `.js.bin` 全 tag=0x01 / **`manifest` 已含 `props: {}`**
> （16 页，其中 13 页是占位）。`props` 不再缺失，桌面点击黑屏的已知根因已消除；下一步是**真机验证**（P0-C，等设备上电），
> 见交接文档 §七。

---

## 目录结构

```
LoliCVi/
├── docs/                      文档：移植指南、根因分析、报告、站点
│   ├── CVI移植通用指南.md           ⭐ 移植流程的权威说明（8 步 + 一键脚本）
│   ├── 输入法修复说明.md            ⭐ CVI 库 RimeIme→Spell 的根因与修复
│   ├── S6P浏览器Miniapp重构计划.md  浏览器小程序的设计决策
│   ├── skills/cvi-amr-port/        Trae skill：移植任务的标准动作
│   ├── reports/                单次分析产出的 HTML 报告
│   └── sites/                  可独立打开的静态报告站点（含第三方前端库）
│
├── projects/                  自己写的小程序 / 工具源码
│   ├── browser-miniapp/        S6P 浏览器小程序（Vue → ES5 → amr）
│   ├── 编译器工具/               S6P-amr 编译器（任意代码 → amr，GUI + 语言转译）
│   ├── CVI移植工具/             CVI 移植工具成品目录（exe + 配套脚本）
│   └── cvi_port_tool/ cvi_port_app/   移植工具的 Python 源码与"工具自身做成 amr"的实验
│
├── tools/                     一次性操作脚本（按用途分组，均可从仓库根执行）
│   ├── analyze/                包结构 / .so / JS 字节码分析
│   ├── rebuild/                按版本重建 CVI 包、补丁注入、终检
│   ├── device/                 adb 设备操作
│   └── research/               外网资料检索
│
├── libs/                      原生库（二进制，不入库）
│   ├── installed_cvi_original.so   CVI 9.4MB 原版（模块名 RimeIme）
│   ├── installed_cvi_spell.so      CVI 9.4MB 修复版（模块名 Spell）⭐ 新版首选
│   ├── installed_cvi_v2089.so      v2.0.89 提取的 10.3MB 新版
│   └── libquickjs_device.so        设备端 QuickJS
│
├── releases/                  移植前后安装包（不入库，按 .so 架构归类）
│   ├── x7p/                    X7P 原版（64-bit AArch64）
│   ├── cvi/                    S6P 可用版（32-bit ARM）
│   ├── apps/                   自研 browser-miniapp 60+ 版
│   └── port/                   PenBili 全系列
│
├── vendor/                    可重新下载的工具链（不入库）
│   ├── quickjs-win64/          QuickJS 2020-07-05（qjs / qjsc）
│   ├── aiot-qjsc/              qjsc20200705.exe ⭐ 产设备可用的 tag=0x01
│   ├── aiot-vue-cli/ penosext-aiot-vue-cli/   官方 SDK 与 fork
│   └── quickjs-win64.zip, qjs_all.zip, arm-gcc-installer.exe
│
├── work/                      解包与中间产物（不入库，可随时重建）
│   ├── loli3-rewrite/          ⭐ Loli3 纯 JS 重写工程（当前主线）
│   ├── dsh-fix/                笔上 DSH 黑屏修复实验（A-F 六变体）
│   ├── _extract_800177/        WPE 云浏览器包解包（含 100MB libWPEWebKit）
│   ├── v136_extracted/         v1.12.136 完整解包（逆向基线）
│   └── samples/                独立的 .js.bin / 字节码 C 样本
│
└── dictpen-vm/                QEMU 词典笔固件模拟器（外部克隆，24.2GB，不入库）
```

> 更细的目录说明、每个子项目的状态、产物与欠账见 [`docs/接力开发交接文档.md`](docs/接力开发交接文档.md)。

---

## 关键事实速查

| 项目 | 值 |
|---|---|
| `.amr` 本质 | 标准 ZIP，内部 `manifest.json` 用 `cert` 记录每个文件的 size + md5 |
| 主应用 appid | `8001687764241341` |
| CVI 原版库 | `libs/installed_cvi_original.so`，9,477,652 B，md5 `0bc8ebefa1202e48df374217995d1a12`，ELF 32-bit ARM |
| CVI 修复库 | `libs/installed_cvi_spell.so`，大小相同，md5 `55c1e593fa371ee4735d10facb917c56`（只改 7 字节） |
| 设备运行时 | QuickJS 2020-07-05；`$falcon` / `bridge` 由设备注入，**不要模拟** |
| 视口 | 逻辑 960×400，屏幕实际 260×640；无 canvas / WebGL / 音频 |
| 事件 | 点击不冒泡：按钮的 div 与其 text 子元素都要绑 `@click` |
| 安装 | `adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/x.amr"` |

> **输入法为什么坏**：CVI 库注册的模块叫 `RimeIme`，而 loli 各版本 JS 都用 `require("Spell")`。
> 从 1.12.113_fixed 起移植时换了 9.4MB 完整库（为修网络），JS 却仍停留在 `Spell` 世代 →
> 取到 `undefined` → 键盘走兜底分支。修复只需把库里的 7 个字节改成 `Spell`，**JS 一个字节都不用动**。
> 详见 `docs/输入法修复说明.md`。

---

## 常用操作

```bash
# 1) 移植一个新版本（X7P → CVI）
python projects/cvi_port_tool/cvi_port.py --analyze releases/x7p/loli_vX.X.X.amr   # 先体检
python projects/cvi_port_tool/cvi_port.py releases/x7p/loli_vX.X.X.amr             # 生成 _cvi 包

# 2) 修复输入法（对已有的 CVI 包）
python projects/CVI移植工具/cvi_ime_fix.py releases/cvi/loli_vX.X.X_cvi.amr
#    -> releases/cvi/loli_vX.X.X_cvi_imefix.amr

# 3) 重建历史版本（按版本号挑选对应脚本）
python tools/rebuild/rebuild_117.py

# 4) 分析包结构 / 校验完整性
python tools/analyze/analyze_1131.py

# 5) 随机图重新构建（工程内自带 qjsc，不依赖 vendor）
python projects/randompic/build.py

# 6) Loli3 重写工程（2026-11 新增主线，12-11 构建已通）
cd work/loli3-rewrite/ui
$env:PATH += ";C:\Users\34784\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin"
pnpm install                  # 首次；typescript 必须钉 5.6.3
node build-inject.js          # 绕过 aiot-cli，直接调 deviceBuild；实测 exit=0
python verify_amr.py          # ZIP/manifest/cert/tag 校验

# 7) 设备端移植工具
python projects/cvi_port_device/build.py            # 只构建
python projects/cvi_port_device/build.py --install  # 构建 + adb 安装

# 8) PenBili 自动同步（发现 → 取流 → 下载 → 注册）
python projects/penbili-port/tools/bili_sync.py
```

脚本会在启动时自动 `chdir` 到仓库根（向上查找 `.git`），因此**必须在仓库内任意目录运行都可**，
但引用的数据路径（`releases/`、`libs/`）都相对**仓库根**。

---

## 二进制文件的存放约定

仓库只提交源码、文档与脚本；下列内容被 `.gitignore` 排除，需要在本机保留：

- `*.amr`：全部移植/修复产物 → `releases/`
- `*.so`、`*.dll`、`*.exe`：原生库与工具 → `libs/`、`vendor/`
- `*.js.bin`：设备端 QuickJS 字节码，由构建脚本生成
- `work/`、`vendor/quickjs-win64/`、`node_modules/`：解包目录与工具链

**换机器后必须自备**：`libs/installed_cvi_original.so`（或 `installed_cvi_spell.so`）。
它是移植的唯一硬前置（从 S6P 已安装的 CVI 原版应用 appid `8001768662037876` 提取）。

---

## 本机环境（已验证）

| 工具 | 状态 |
|---|---|
| Python 3.14 | `C:\Program Files\Thonny\python.exe`（PATH 上的 `python` 是失效的商店别名） |
| 7-Zip 26.05 | `C:\Program Files\7-Zip\7z.exe`（截断 ZIP 修复用） |
| QuickJS | `vendor/quickjs-win64/bin/qjs.exe`（`qjsc -c` 可出 C，但不能直接出 exe） |
| Node / pnpm | ✅ v24.21.0，`C:\Users\34784\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin`（需手动加 PATH）。⚠️ Node 24 已移除 `process.binding('http_parser')`，`aiot-cli` 原命令跑不了，Loli3 改用 `build-inject.js` 直调 `deviceBuild` |
| qjsc 20200705 | `vendor/aiot-qjsc/qjsc20200705.exe` —— 官方版，**直接产 device 认的 `tag=0x01`**，纯 JS 包在 Windows 上即可构建 |
| adb | `E:\A DL\adb.exe`（35.0.2），认证 `adb shell auth` → 密码 `125493` |

> **控制台中文乱码**：`tools/` 下的分析脚本直接 `print` 中文，Windows 控制台默认代码页会显示为乱码
> （文件内容本身是 UTF-8，不受影响）。查看输出前先执行 `chcp 65001`，或设 `$env:PYTHONIOENCODING='utf-8'`。

---

## 免责与来源说明

`work/`、`docs/sites/` 中的解包内容与静态报告用于兼容性研究，
原始程序版权归原厂商所有，请勿再分发提取出的原生库与安装包。
