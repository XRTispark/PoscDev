# 証呔APP 3.4.0（arm64）移植可行性分析

> 分析对象：`証呔APP-3.4.0-arm64.amr`（45,677,539 B，341 条目）
> 分析时间：2026-12-24；基于本仓 `libs/installed_cvi_*.so` 与 `docs/接力开发交接文档.md` §三的既有事实
> 结论：**结构上可移植，但功能面会大幅缩水**。详见第五节。

---

## 一、包体检

| 项 | 值 |
|---|---|
| ZIP 完整性 | ✅ 341 条目，`testzip` 无损坏 |
| appName | `计算器`（实际是计算器入口 + 隐藏桌面的 Loli 衍生全功能应用） |
| appid / version | `8001687764241400` / `3.4.0` |
| quickjs | `{"version":"20200705","bigNum":false}` |
| manifest 顶层键 | **6 个**（`appName/version/appid/icon/quickjs/cert`）——**缺 `props`** |
| cert | 340 项，**全部 size+md5 校验通过**；`manifest.json` 本身不在 cert 内（正常） |
| 解压后总大小 | 67.87 MB |

### 体积构成（解压后）

| 部分 | 大小 | 说明 |
|---|---|---|
| `assets/offline-ocr.tar.gz` | 28.41 MB | Debian **aarch64/glibc** 版 tesseract 5 + 依赖（解包 198 个成员，含 31 MB `libicudata`） |
| `assets/offline-dictionary/` | 28.03 MB | ECDICT/CC-CEDICT JSON 分片（35 个 en + 16 个 zh），**架构无关** |
| `libs/*.so` | 6.11 MB | 3 个 **AArch64** 原生库 |
| `*.js.bin` | 2.91 MB | 94 个 QuickJS v1 字节码 |
| `images/` | 2.31 MB | 171 个 PNG |
| `rime/` | 0.04 MB | **只有 package.json 与许可证**，真正的 34.6 MB 词库 zip 不在包内（运行时下载） |

---

## 二、原生层（决定移植上限）

| 文件 | 大小 | 架构 | md5 | CVI 侧对应 |
|---|---|---|---|---|
| `libs/libjsapi_bridge.so` | 5,854,416 | ELF64 AArch64 | `899f37c9b283c668…` | ✅ 可换 9.4 MB CVI ARM32 库 |
| `libs/libjsapi_account_http.so` | 16,552 | ELF64 AArch64 | `b209205daa7b8ed2…` | ❌ 无，仓内/设备上均无此模块 |
| `libs/libjsapi_pstore_license.so` | 537,136 | ELF64 AArch64 | `70517cf9344ace28…` | ❌ 无（`pstore-rk-1.15` 里的同名库也是 AArch64） |

该 bridge 的模块面（从符号扫描）：`SpellBridge / FilesBridge / ShellBridge / VideoBridge / FetchBridge / DatasBridge / ChatyBridge / CameraBridge / HttpServerBridge / McFastBridge`。

CVI 9.4 MB 库（`installed_cvi_original.so`）注册的是 **RimeImeBridge + DatasBridge + FilesBridge + ShellBridge + VideoBridge + FetchBridge + Dbase + Audio**；
`ChatyBridge / CameraBridge / McFastBridge / SpellBridge` 均**不存在**（`_spell.so` 只是把 RimeIme 改名成 Spell）。

定点对比（JS 用到 vs CVI 库是否含该符号）：

| API | 应用 JS | CVI spell 库 | CVI v2.0.89 库 |
|---|---|---|---|
| `startTextEdit / closeTextEdit` | 用 | ❌ | ❌ |
| `captureScreenshot / screenshot` | 用 | ❌ | ❌ |
| `listDir / removeFile` | 用 | ❌ | ❌ |
| `registerPstoreLicenseModule` | 用 | ❌ | ❌ |
| `openSystemVideo / downloadFile / rename / execAsync` | 用 | ✅ | ✅ |
| `startLocalHttpServer / stopLocalHttpServer` | 用 | ✅ | ✅ |
| `fetch / crypto / base64 / image / readFile` | 用 | ✅ | ✅ |

**离线 OCR 包不可用**：`assets/offline-ocr.tar.gz` 内全部是 `class=2, machine=0xB7`（AArch64）+ Debian glibc 2.36 依赖，
S6P 是 ARMv7/Buildroot，连 32 位都不是，**无法执行**；且 `app.js.bin` 启动时就会 `tar -xzf` 安装并对
`/userdisk/shota-offline/ocr/shota-tesseract-ocr` 做 `--probe`，失败分支只打印 `OCR_BUNDLE_INVALID`（有兜底，不会崩）。
另有 X7P 原厂 `libmini-nmt.so`、`*.rknn`（RKNN NPU）路径，S6P 无对应硬件。

---

## 三、JS 层（移植的有利面）

- **94 个 `.js.bin` 全部是 QuickJS v1 字节码（首字节 `0x01`），共 46,574 个 atom，无一解析失败** → 与架构无关，S6P 的 QuickJS 2020-07-05 可直接读。
- 框架与已在 S6P 跑通的 loli 1.15/1.16/1.17 CVI 包同代：同样使用 `isSingleJsBundle`、`$workspace`、`$appid`、`setViewPort`、`Page/App`、`require('bridge')`。**runtime 契约风险比预想小**。
- `bridge-20b6ed55.js.bin` 自带降级：宿主无 `bridge` 模块时只 `console.warn("[bridge] 宿主无 bridge 模块，原生能力不可用")`，不会直接崩。
- 模块使用面：`bridge(43 文件) / Dbase(33) / Shell(29) / Datas(27) / Fetch(24) / Files(14) / Video(10) / Spell(6) / RimeIme(2) / Chaty(4) / HttpServer(2) / Camera(2) / account_http(5) / pstore_license(3)`。
- 页面：16 个主页面（计算器、桌面、files/video/camera/keyboard/settings/account/donation/reader/gallery/shell/amrinstall/pstore/spaceclean + penchat/qqbot/fusion/bilis/rccws/tools/timetable/comic/music/novel）+ 7 个 `apps_t2s_*`（输入法/朗读子系统）。

### 启动链路依赖（`app.js.bin` → `desktop.js.bin`）

- 计算器入口 → 输入 `1999` + 等号 → 进入隐藏桌面；入口码存 `Dbase`。
- `app.js` 启动即安装/探测 OCR、下载 `spell_dict.txt`（`https://sq.shotayc.com/a/posc/spell_dict.txt`）、开 `Shell` 探针。
- `desktop.js` 引 `account_http`、`pstore_license`（`registerPstoreLicenseModule`、`runPstoreUpdateCheck`），并含 `HttpServer` 停止逻辑。

---

## 四、能力对照（S6P + CVI 库 vs 本应用）

| 能力 | S6P 可得性 | 影响 |
|---|---|---|
| 计算器 / 入口码 / 页面框架 / 主题 / 图片 | ✅ 纯 JS + Dbase | 可完整工作 |
| 网络（Fetch/http）/ 下载 | ✅ | 可用 |
| 文件、Shell、视频、音频 | ✅（CVI 库） | 基本可用 |
| 输入法（Spell） | ✅ 需用 `installed_cvi_spell.so`（或 imefix 后的库） | 中文输入可用 |
| 输入法（RimeIme） | ⚠️ 只有 `installed_cvi_original.so` 提供；与 Spell 二选一 | `apps_t2s_input` 同时 require 两者，可能降级 |
| Chaty（AI 对话） | ❌ CVI 库无 ChatyBridge | AI 工作台/融合页/账号页不可用 |
| Camera（拍照取字） | ❌ | 相机相关不可用 |
| McFast | ❌（JS 未直接引用） | 影响有限 |
| `account_http`（账号登录） | ❌ 无 ARM32 实现 | 登录/同步不可用（进入桌面可能受影响） |
| `pstore_license`（商店授权/更新） | ❌ 无 ARM32 实现 | 商店更新/授权不可用 |
| 截图（`captureScreenshot`） | ❌ CVI 库无此方法 | 「AI 超级截屏」不可用 |
| 离线 OCR（tesseract） | ❌ AArch64 + glibc；S6 的离线 OCR 是另一套（CVI NPU 笔尖扫描，见 §四·二） | 截图取字/OCR 降级为空 |
| 离线词典（JSON） | 🟡 数据可读，但源码注释写明「当前未接入 ShotaAPP 桥」 | 大概率未启用 |
| Rime 万象词库 | ❌ 包内只有元数据，需运行时下载 34.6 MB 并解包 77 MB | 空间/内存风险 |

### 四·二、外援情报：`ls-jl/PenChat` 证实 S6 有离线 OCR（但形态不同）

2026-12-24 核对 GitHub `ls-jl/PenChat` 的文档与依赖锁，确认 S6（CVI cv1826）上**确实存在可离线运行的 OCR**，
但它不是 tesseract，也不是给普通 miniapp 用的：

| 项 | 事实（来自 `docs/S6-ARMV7-DEV.md`、`docs/SCANNER-PLATFORMS.md`、`native/scanner/cvi-dependencies.lock.json`） |
|---|---|
| 模型 | `pintu_rgb32_int8_experimental.cvimodel`，18,001,072 B，INT8，`model_target=cv182x`，model_format 1.4 |
| 推理库 | 设备自带 `/oem/YoudaoDictPen/output/libs/libcviruntime.so`（592,884 B，1.4.0 t2.2.0），**随设备、不分发**；只用 `CVI_NN_*` 公开 API |
| 输入/输出 | NCHW `[32,3,144,80]` FP32（灰度复制成 RGB、尾帧 `[124,116,104]` 填充），九路输出按名称匹配 |
| 采集 | 笔尖 sensor PAG7920 320×240 灰度；S6 视频节点 `/dev/video109`；有效纸面区 `[112,8,160,192]`；白光 GPIO 492 |
| 形态 | **笔尖扫描 + 32 帧拼接 + NPU 推理**，用于键盘划扫输入；不是「传一张图返回文字」的通用 OCR |
| 构建 | ARMv7 hard-float / GCC6 / glibc 2.23，另用 clang18 + GCC6 sysroot 编 C++17；产物 `8001792332371649.0_2_34-cv1826-s.amr` 已上机 |
| 系统通道 | 还有「笔头扫描键 → 系统 OCR」交接，回调名 `scanWordResultChanged` / `apolloScanWordResultChanged`（証呔 的 `global-runtime` 也引用了它） |

对本应用的含义：

1. **不能直接救活截图 OCR**：証呔 的 OCR 是对 **屏幕截图** 调 tesseract；PenChat 的模型是在 320×240 笔尖灰度图上做
   纸面文字拼接，训练域与输入形态都不同，不能拿来当通用图片 OCR。
2. **也不是 JS 可调用的能力**：PenChat 是原生 LVGL 应用（自带 scanner 进程），OCR 没有暴露成 `libjsapi_*.so` 模块；
   系统 OCR 只有「笔头扫描键触发」这一条链路，没有「传图片/传文本」入口（証呔 自己的 atom 里也写了这一点）。
3. **真正的可复用点**：ARM32 hard-float 工具链、AMR 打包与架构/CRC 校验的现成实践，可用于给
   `account_http` / `pstore_license` 写 ARM32 桩；以及 `$am`（S6 的模块名）、`/oem/.../libs` 等设备 ABI 事实。
4. **结论修正**：S6 不是「没有 OCR」，而是「有笔尖扫描式离线 OCR，没有截屏式 OCR」。本应用要 OCR，
   等于要新写一个 ARM32 原生模块把截图喂给 CVI 模型/系统 OCR —— 超出「换 .so + 改 cert」的移植范围。

---

## 五、结论

**可移植性评级：B（有条件可移植，功能大幅缩水）**

1. **能移植的部分**：ZIP/manifest/cert 规范、QuickJS v1 字节码、Vue 风格渲染、`$falcon` 契约都与 S6P 现有 CVI 包同代，
   替换 `libs/libjsapi_bridge.so` 为 9.4 MB ARM32 库 + 同步 cert + 补 `props: {}` 即可产出结构合法的包。
2. **移植后预期可用**：计算器入口 → 隐藏桌面 → 设置/文件/阅读器/音乐列表/视频等纯 JS + 通用桥功能；网络请求可用。
3. **移植后必然不可用**：AI（Chaty）、相机、账号登录（account_http）、商店授权/在线更新（pstore_license）、
   AI 超级截屏（截图 + OCR），以及依赖 RKNN/NMT 的原厂能力。
4. **体积/资源风险**：67.87 MB 解压 + 28 MB 词典分片 + 运行时 34.6 MB Rime 词库，S6P 的内存与 `/userdisk` 空间需实测；
   OCR 包（28.41 MB）在 S6P 上是纯死重，建议直接删除。
5. **与「重写」路线对比**：本应用 90% 的价值集中在 AI/截屏/OCR/账号这些 **S6P 拿不到的原生能力**上；
   如果目标是完整复刻，继续投入 `work/loli3-rewrite`（纯 JS + Vue 3）比硬移植更划算；如果只想要计算器外壳 + 部分工具，移植成本很低。

---

## 六、建议的下一步（按性价比排序）

### 方案 A：POC 试移植（验证「能不能启动」）

1. 复制包到 `work/`，替换 `libs/libjsapi_bridge.so` → `libs/installed_cvi_spell.so`（保 `Spell`；若要 `RimeIme` 则用 `installed_cvi_original.so`）。
2. 同步 `manifest.cert` 中该文件的 size+md5；`manifest` 顶层补 `"props": {}`。
3. 删除 `assets/offline-ocr.tar.gz`（及可选删除 `assets/offline-dictionary/`），同步 cert 条目，包体可从 45.7 MB 降到 ~17 MB（删词典则 ~11 MB）。
4. `account_http` / `pstore_license` 先保留（AArch64，运行到 `require` 时会失败）；上机看是「桌面进不去」还是「只有对应页面报错」。
5. 设备上电后按 `docs/CVI移植通用指南.md` 安装，重点验证：计算器→1999→桌面、设置、文件、阅读器；`adb logcat -s miniapp` 观察模块加载错误。

### 方案 B：补齐私有原生库（成本中高）

- 用 `vendor/penosext-toolchain`（ARMv7 glibc）重写 `libjsapi_account_http.so` 与 `libjsapi_pstore_license.so` 的 ARM32 桩/实现。
- 前置工作：从 JS 侧提取这两个模块实际调用的方法名（字节码 atom + 调用点），确定最小 API 面；`pstore_license` 还涉及授权协议，逆向成本高。
- Chaty/Camera/McFast 无源码，无法补齐，只能改 JS 走 HTTP 降级或删页面。

### 方案 C：不移植，按需重写

- 把「计算器入口 + 隐藏桌面」这套壳在 `work/loli3-rewrite` 里复刻，需要的功能（阅读器/音乐/文件）逐页做纯 JS 版；
  原生能力按 `loli3` 的 P1-1 决策分批接 bridge。长期维护性最好。

### 上机必须确认的未知项

1. S6P 的 `miniapp_cli` runtime 是否接受 `isSingleJsBundle` 的单包布局（同代 CVI 包用过，风险低但需实证）。
2. 缺 `account_http` 时 `desktop.js` 是整页失败还是局部降级。
3. 67.87 MB 解压 + 词库下载后的 `/userdisk` 余量与启动内存。
4. `props` 补齐后桌面点击是否不再黑屏（对应交接文档 §7.0.1 的已知根因）。

---

## 七、关键数据速查

```
amr          45,677,539 B / 341 条目 / 解压 67.87 MB
appid        8001687764241400     version 3.4.0     appName 计算器
quickjs      20200705             manifest keys 6（无 props）
cert         340 项全过（manifest 不计入）
bridge       5,854,416 B  AArch64  md5 899f37c9b283c6682a2c3c2307af5db9
account_http   16,552 B  AArch64  md5 b209205daa7b8ed289e941d034900e91
pstore_license 537,136 B AArch64  md5 70517cf9344ace28c53ed22d1ecdff30
js.bin       94 个 / 46,574 atom / 全部 v1 tag=0x01
ocr          tesseract 5 + 198 成员 / 全部 AArch64(0xB7) / Debian glibc
dict         35 en + 16 zh JSON 分片（架构无关，28.03 MB）
```

---

## 八、试移植产物（POC，2026-12-24）

产物：[`releases/cvi/証呔APP-3.4.0_cvi.amr`](../releases/cvi/証呔APP-3.4.0_cvi.amr)（16,390,012 B）
构建脚本：[`work/zhengchi_port/build_cvi.py`](../work/zhengchi_port/build_cvi.py)

| 项 | 原始 | 试移植后 |
|---|---|---|
| 大小 | 45,677,539 B | **16,390,012 B（−28.4 MB）** |
| 条目 | 341 | 340（删 `assets/offline-ocr.tar.gz`） |
| `libs/libjsapi_bridge.so` | 5,854,416 B AArch64 `899f37c9…` | **9,477,652 B ARM32 `55c1e593…`（`installed_cvi_spell.so`）** |
| manifest keys | 6（无 props） | **7（`props: {}`）** |
| cert | 340 项 | 339 项（全部 size+md5 通过） |
| `.js.bin` | 94 个 tag=0x01 | 94 个 tag=0x01（未改动） |
| 其余条目 | — | 逐文件 md5 与原始一致 |
| appid / version / appName | `8001687764241400` / `3.4.0` / `计算器` | 不变 |

结构校验结果：ZIP `testzip` 无损坏；cert 无缺失、无 md5/大小不符；除 `manifest.json` 外所有条目都在 cert 内。

未做的事（留给上机决策）：`account_http` / `pstore_license` 仍为 AArch64（保留用于观察失败形态）；
`assets/offline-dictionary/` 28 MB 仍保留；RimeIme 未提供（本包只补 `Spell`）。

