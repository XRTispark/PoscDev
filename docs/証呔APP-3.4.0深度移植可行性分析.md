# 証呔APP 3.4.0（arm64）深度移植可行性分析

> 2026-12-25 · 静态分析 + 设备侧只读取证回填（§3.9、§七）
> 源包：`.uploads/5c7cf921-…_証呔APP-3.4.0-arm64.amr`（45,677,539 B，md5 `3258a216efaadf1f38687ac0ce128576`）
> 分析器：`tools/analyze/zhengchi_deep_port.py` · 数据：`work/zhengchi_deep/analysis.json`
> 对比基准：`libs/installed_cvi_spell.so`（9,477,652 B，md5 `55c1e593fa371ee4735d10facb917c56`，模块名已改为 `Spell`）

---

## 一、结论先行

**换 CVI 库能启动、能进桌面，主体功能（文件、阅读器、音乐、视频、网络请求、计算器、设置、离线词典）可用；
账号、商店授权/升级、AI 对话、相机、截屏 OCR 五块缺原生能力。其中前三块协议/方法表已知、可用 ARM32 桩补齐；
相机在 S6 上**没有 `gst-launch-1.0`**（只有 ffmpeg 4.4 + 8 个 `/dev/video*`），CameraBridge 的 gst 管线直接不可用；
截屏 OCR 包内 tesseract 是 AArch64 + glibc 2.36，而 S6 是 glibc 2.23，**不能直接执行**；但 S6 自带原厂
`libyocr.so` / `libYoudaoStitch.so` / `libcapt.so`，存在「写 ARM32 wrapper 调原厂 OCR」的替代路径（需逆向接口）。**

三档一句话：

| 档 | 内容 |
|---|---|
| 外壳 + 主体（A） | 94 个 bundle 全部是架构无关的 QuickJS v1 字节码；CVI 库具备 Shell / Files / Video / Audio / Datas / Fetch 六个模块 |
| 主体可修（C） | 账号 `account_http`、商店授权 `pstore_license`、AI 对话 `Chaty`、输入法补方法、本地控制 HTTP |
| 核心能力缺失（D） | 相机（无 gst，只有 ffmpeg + video 节点）、截屏 OCR（包内 tesseract 为 AArch64/glibc 2.36；设备有原厂 `libyocr.so` 可作替代但需逆向） |

两个反直觉的发现（与计划假设不同，已按证据修正）：

1. **`McFast` 是死模块**：app 的 bridge 里有 `McFastBridge`（drawSprite/renderFrame/setTile…），但 94 个 bundle 里
   `McFast`、`renderFrame`、`drawSprite`、`clearTiles` 等 atom **全部为 0**。不用补。
2. **输入法不是「改名即用」**：CVI 库的 `RimeImeBridge` 只有 11 个方法，app 的 `SpellBridge` 有 18 个；
   缺 `init`、`search`、`searchT9`、`setStateCallback`、`dumpDict`、`reload`、`debug`，而
   `tools_keyboard` / `apps_t2s_input` 确实在用 `init`、`search`、`setStateCallback`、`dumpDict`。
   改名后键盘能起，但搜索与状态回调会走兜底（app 自带「bridge.RimeIme / bridge.Spell 都不可用」等降级文案）。

---

## 二、分级标准

| 档 | 定义 | 判定依据 |
|---|---|---|
| **A** | 换库即用 | CVI 库已有同名/同能力模块与方法 |
| **B** | 纯 JS 可改 | 无原生依赖，或可用 A 档模块改写 |
| **C** | 需 ARM32 原生桩 | 方法表/协议可从 `.so` 字符串还原，SDK + 交叉工具链具备 |
| **D** | 需设备私有能力 | 依赖 SoC 外设/原厂固件，S6 缺失或形态不匹配 |
| **E** | 不可行 | AArch64/glibc 二进制或硬件能力完全缺失 |

---

## 三、证据基础

### 3.1 包体

| 项 | 值 |
|---|---|
| 条目 / 大小 | 341 / 45,677,539 B（ZIP 完整，cert 340 项） |
| manifest | 6 键：`appName`（计算器）、`appid`（8001687764241400）、`version`（3.4.0）、`icon`、`quickjs`、`cert` —— **无 `props`** |
| JS | 94 个 `.js.bin`，全部 tag=0x01，atom 共 **46,574** 个（94/94 解析成功，无空表） |
| 体积构成 | OCR tar 29,785,693 B · 离线词典 29,396,416 B · JS 3,053,002 B · 原生库 6,408,104 B · 其余 2,519,564 B |

`props` 缺失对应已知的 S6「桌面点击黑屏」根因（见 `docs/桌面点击黑屏根因.md`），试移植包已补 `props: {}`。

### 3.2 两套 bridge 的类差集（`_ZTI/_ZTV` 精确提取）

| 类 | 証呔 app bridge | CVI 9.4MB 库 |
|---|---|---|
| ShellBridge | ✅ | ✅ |
| FilesBridge | ✅ | ✅ |
| VideoBridge | ✅ | ✅ |
| DatasBridge | ✅ | ✅ |
| FetchBridge | ✅ | ✅ |
| AudioBridge | — | ✅（CVI 多出） |
| SpellBridge | ✅（18 方法） | — |
| RimeImeBridge | — | ✅（11 方法） |
| **CameraBridge** | ✅ | ❌ |
| **ChatyBridge** | ✅ | ❌ |
| **HttpServerBridge** | ✅ | ❌ |
| **McFastBridge** | ✅ | ❌ |
| **SpellBridge（同名）** | ✅ | ❌ |

app 自带 bridge 共 9 个类（Camera/Chaty/Datas/Files/HttpServer/McFast/Shell/Spell/Video）+ Fetch。
CVI 库 6 个类（Audio/Datas/Files/RimeIme/Shell/Video）+ Fetch。

### 3.3 缺失模块在 JS 中的使用面

| 模块 | 出现 bundle 数 | 主要 bundle |
|---|---|---|
| Camera | 2 | `tools_camera`、`global-runtime` |
| Chaty | 4 | `account-runtime`、`apps_fusion`、`global-runtime`、`tools_account` |
| HttpServer | 2 | `desktop`、`global-runtime` |
| McFast | **0** | —（死模块） |
| Spell | 6 | `app.js`、`apps_t2s_input`、`tools_keyboard`、`global-runtime` 等 |
| RimeIme | 2 | `apps_t2s_input`、`apps_t2s_selfcheck` |
| account_http | 7 | `apps_fusion`、`apps_penchat`、`apps_timetable`、`desktop`、`tools_account`、`tools_donation`、`tools_settings` |
| pstore_license | 3 | `desktop`、`tools_settings`、`translation-service` |

### 3.4 方法表对照

**SpellBridge（app）vs RimeImeBridge（CVI）**

| app 有 | CVI 有 | CVI 缺 |
|---|---|---|
| init, start, reload, search, searchT9, processKey, changePage, selectCandidate, clearComposition, createSession, destroySession, syncUserData, clearLearning, importLegacyWords, setStateCallback, dumpDict, getStatus, debug | start, getStatus, createSession, processKey, selectCandidate, changePage, clearComposition, destroySession, syncUserData, importLegacyWords, clearLearning（11） | **init, reload, search, searchT9, setStateCallback, dumpDict, debug（7）** |

**缺失模块的方法表（从 app bridge 符号提取）**

| 模块 | 方法 |
|---|---|
| ChatyBridge | start, stop, send, request, getState, updateConfig, forceReconnect, sendHeartbeatNow, setEventCallback, updateActivityStatus |
| CameraBridge | openPreview, closePreview, capture, setCrop, getState, startRecord, stopRecord, releaseAll, cleanupAll（内部：buildPreviewCmd/buildCaptureCmd/buildRecordCmd、isValidVideoDevice、shellQuote） |
| HttpServerBridge | start, stop, respond, getState, setEventCallback |
| McFastBridge | drawSprite, renderFrame, setTile, setColor, clearTiles, setSprite, getVersion（JS 未使用） |

**CVI ShellBridge 已具备的本地 HTTP 能力**（可作为 HttpServerBridge 的替代基座）：
`startLocalHttpServer`、`stopLocalHttpServer`、`getLocalHttpServerInfo`、`ensureHttpServer`、`onHttpClientStart/Finish`、`registerHttpProxyTarget`、`getHttpProxyTarget`、`getAbsoluteFileUrl`、`getLocalFileUrl`、`readFileChunkBase64Async`。

### 3.5 两个插件库（独立 `.so`，不属于 bridge）

| 库 | 大小/架构 | 导出 | 从字符串还原的接口 |
|---|---|---|---|
| `libjsapi_account_http.so` | 16,552 B / AArch64 | 仅 `custom_init_jsapis` | 模块名 `account_http`；端点 `/api/user/login`、`/api/user/register`、`/api/user/auth/logout`、`/api/user/self/groups`、`/api/token/auto-groups`、`/api/user/models`、`/v1/models`、`/api/status`；健康检查 `https://39.105.231.60/healthz`；主域 `https://chat.1232rve.icu`；头 `Authorization`、`X-Auth-Session`、`New-Api-User`、`Idempotency-Key`、`Origin: https://tokenrouter.best`；依赖仅 `libcurl.so.4` + `libc` |
| `libjsapi_pstore_license.so` | 537,136 B / AArch64 | 仅 `custom_init_jsapis` | 方法 `checkUpdate`、`applyUpdate`、`decryptContent`、`clearCache`、`getSponsors`、`setSponsors`、`clearSponsors`；下载到 `/tmp/pstore_update_*.amr` 后 `popen("miniapp_cli install … 2>&1")` 并匹配 `"ret": 0`；含反调试字符串（`TracerPid`/`LD_PRELOAD`/`frida`/`xposed`/`strace`…） |

### 3.6 端点（98 个 URL / 40 个域名，按域名聚合）

| 域名 | 次数 | 用途 |
|---|---|---|
| api.bilibili.com | 25 | B 站 |
| 127.0.0.1 | 7 | 本地控制面板（18090 `/mc` `/clip` `/gl`，18093 `/lmc`） |
| tokenrouter.best | 6 | AI 网关 |
| music.163.com | 4 | 网易云 |
| www.bilibili.com | 4 | B 站 |
| 39.105.231.60 | 3 | 账号服务健康检查 |
| passport.bilibili.com | 3 | B 站登录 |
| chat.1232rve.icu | 2 | AI/账号 API |
| sq.shotayc.com | 2 | 词典/词库下载 |
| 其余 | 1~2 | 音乐 API、天气、图标、小说源等 |

### 3.7 原生资产

| 资产 | 大小 | 架构 | 结论 |
|---|---|---|---|
| `libs/libjsapi_bridge.so` | 5,854,416 B | AArch64 | 换 CVI 版 |
| `libs/libjsapi_pstore_license.so` | 537,136 B | AArch64 | 需 ARM32 重写 |
| `libs/libjsapi_account_http.so` | 16,552 B | AArch64 | 需 ARM32 重写 |
| `assets/offline-ocr.tar.gz` | 29,785,693 B（解压 73,499,127 B） | **54 个 ELF 全 AArch64** | S6 不可执行 |
| `assets/offline-dictionary/` | 29,396,416 B | 纯 JSON | 架构无关 |

OCR 包内容：`shota-tesseract-ocr`（sh 包装脚本，`--probe` / `<绝对路径图片>`）、
`tesseract 5.3.0`（AArch64）、`ocr-watchdog`（静态 AArch64 musl）、52 个非 glibc 运行库、
`tessdata/chi_sim.traineddata`（2,469,156 B）与 `eng.traineddata`（4,113,088 B）。
包内 README 自述：Target X7（aarch64 Linux，glibc 2.36），默认路径 `/userdisk/shota-offline/ocr`。

### 3.8 应用自描述字符串（来自 atom 表，可作为模块边界的直接证据）

- `global-runtime`：`jsapi/src/bridge.cpp: 导出 Shell/Video/Files/Fetch/Spell/Dbase/Chaty/HttpServer/Camera，无词典/翻译/OCR/TTS`
- `global-runtime`：`jsapi/src/Spell/Spell.h: 仅输入法 search/searchT9/processKey，无词典释义/翻译接口`
- `adapter`：`dictpen-fw/docs/固件能力盘点.md 记载 VM 中 libyocr/libYoudaoStitch 已桩化，OCR 功能不可用，不能以 VM 结果代替真机`
- `adapter`：`目标 X7（960x266）的固件镜像不在工作区…以下结论来自 X7 Pro 镜像与既有文档，不等同 X7 实测`
- `app.js`：OCR 包解压后 `test -x "$stage/shota-offline/ocr/shota-tesseract-ocr" && … --probe … || echo OCR_BUNDLE_INVALID`

### 3.9 设备侧只读取证结果（S6P，2026-12-25 用户执行）

| 检查 | 结果 | 对分析的影响 |
|---|---|---|
| `/usr/bin` 里的 gst/tesseract/ffmpeg/v4l2 | **只有 `ffmpeg`**（无 `gst-launch-1.0`、无 `tesseract`、无 `v4l2-ctl`） | `CameraBridge` 内部拼的 `gst-launch-1.0 v4l2src` 无法执行 → 相机不能换库即得 |
| `/dev/video*` | `video100,102,103,104,105,106,107,109`（8 个） | 有采集节点；`video109` 是 PenChat 用的笔尖扫描节点，其余节点用途待确认 |
| `/oem/YoudaoDictPen/output/libs` | `libyocr.so`（2,745,132 B）、`libYoudaoStitch.so`（523,024 B）、`libcapt.so`（8,941,004 B）、`libmini-nmt.so`（2,470,396 B）、`libytts.so`（4,451,580 B）、`libcviruntime.so`（592,976 B）、`libcvikernel.so`（589,608 B）、`libopencv_ml/objdetect 3.2`、`libyddal_*` 全家桶、`libopencc`、`libfuzzy_search`、`libbf`、`libcpr`、`libpcre`、`libyoudao_afe_lim`、`libyoudao_player_lim` | **S6 有原厂 OCR/拼接/翻译/TTS/NPU 库**（ARM32）；但都是自有 C/C++ API，不是 tesseract CLI，也不是 `libjsapi_*.so` |
| `/usr/lib` | `libcurl.so.4.7.0`（7.77.0）、`libcviruntime.so`、`libsqlite3.so.0.8.6`；**未见 libstdc++**（可能在别处，CVI bridge 依赖它） | 账号/授权桩可链接设备 curl 7.77；C++ 桩需注意 libstdc++ 来源 |
| `/lib/libc.so.6` | **glibc 2.23**（Buildroot） | 包内 tesseract 要求 glibc 2.36 → 确认不可执行；本机交叉工具链 sysroot 是 glibc 2.27，桩需用 `readelf -V` 核对符号版本（只用老符号即可） |

### 3.10 上机反馈（2026-12-25）：计算器可进、桌面黑屏 → 根因与 v2 修复

**现象**：v1 试移植包（换 CVI 库 + `props: {}` + 删 OCR 包）装到 S6 后，计算器界面可进，桌面黑屏。

**根因（静态证据）**：

- `desktop.js.bin` 顶部 import 列表：`bridge`、`account_http`、`pstore_license`、若干本地 JS 模块。
- 同样顶部 import `account_http` 的还有 `tools_settings`、`apps_fusion`、`apps_penchat`、`apps_timetable`、`tools_account`、`tools_donation`；`tools_settings` 同时 import `pstore_license`。
- v1 包里这两个插件仍是 **AArch64** `.so`，S6 无法 `dlopen` → `custom_init_jsapis` 不会被调用 → QuickJS 找不到模块加载器 → 模块链接抛错 → 整页创建失败 → 黑屏。
- 计算器页（`index.js.bin`）只 import `bridge` 与本地模块，不依赖这两个插件，所以能正常进入。

**v2 修复**（`tools/rebuild/build_zhengchi_cvi_v2.py`）：

| 项 | v1 | v2 |
|---|---|---|
| `libs/libjsapi_account_http.so` | 16,552 B AArch64 | **11,964 B ARM32 占位库**（纯 C，仅需 libc GLIBC_2.4；导出 `default`/`AccountRequest`/`AccountHTTP`/`begin`/`poll`/`cancel`/错误常量；所有请求返回 `NETWORK` 降级） |
| `libs/libjsapi_pstore_license.so` | 537,136 B AArch64 | **576,120 B ARM32 真实现**（取自 `releases/cvi/pstore-glibc-S.amr`；方法表与 AArch64 版一致，最高 GLIBC 2.7 / GLIBCXX 3.4.21，设备可满足） |
| `props` | `{}` | **完整 `addDesktop` 32 平台表**（设备桌面图标与启动链路需要） |
| `assets/offline-ocr.tar.gz` | 已删 | 仍删 |

产物：`releases/cvi/証呔APP-3.4.0_cvi_v2.amr`（16,440,068 B，md5 `d0e5f3050456bace364cca4a71e3412f`）。
预期：桌面可渲染；账号/商店/AI/相机/OCR 走降级文案。仍需上机验证桌面与设置页。

### 3.11 S6P 虚拟机联调结果（2026-12-25，dictpen-vm / s6pro）

用 `dictpen-vm` 的 s6pro QEMU 虚拟机（armhf 用户态，与真机同构）装包实测：

| 步骤 | 结果 |
|---|---|
| `miniapp_cli install` / `start` | `{"appid":"8001687764241400","ret":0}` |
| 引导页 → 计算器 | 正常；输 `1999` 按 `=` |
| 隐藏桌面 | **正常渲染**（証呔APP 3.4.0 预览 + 浏览器 / PStore / 笔上QQ / 証呔 Chat / 証呔AI 卡片），无 `could not load module` |
| 账号页 | 显示「账号服务尚未就绪，可继续使用访客模式」→ `account_http` 占位库降级正常 |
| 设置页（`tools_settings`，顶部 import 两个插件） | 正常渲染；账号 tab 同上降级 |
| 証呔 Chat / 証呔AI 工作台 | 正常打开；AI 页提示「先选择 AI 服务」 |
| 点「检查更新」 | v2 报 `TypeError: not a function at execPstoreUpdateCheck`；v3 已无该异常 |

**v2 的遗留问题（VM 发现）**：pstore-glibc-S 的 ARM32 真实现是**旧版同步 API**——
`checkUpdate(appid)` 直接返回 `{ok, reason, has_update, version, force_update, …}`，没有 `.then`；
而 証呔 的 JS 按新版异步 API 调用 `.then(...)` → TypeError。

**v3 修复**：`libjsapi_pstore_license.so` 改为纯 C 占位库（12,308 B，仅 libc），
`checkUpdate` 返回 Promise 并 resolve `{ok:true, hasUpdate:false, has_update:false, …}`（同时给两种字段命名），
其余 7 个方法返回 resolved Promise / 空值；不再有 JS 异常，代价是「检查更新」恒为无更新、不执行在线升级。

产物：`releases/cvi/証呔APP-3.4.0_cvi_v3.amr`（16,162,653 B，md5 `fe3fad4d8bc5533f4ca0d4eba17d94b3`）。

---

## 四、能力矩阵

| # | 能力 | 承载 | 证据 | 档 | 补齐动作 |
|---|---|---|---|---|---|
| 1 | 桌面 / 计算器 / 设置 | 纯 JS + Shell/Datas | CVI 有 Shell/Datas；94 bundle 解析通过 | **A** | 换库 + 补 `props: {}` |
| 2 | 文件管理 / 阅读器 | Files + Datas | CVI `FilesBridge`：listFiles/fsAction/readFile/readFileChunkBase64Async；`DatasBridge`：list/read/write/remove | **A** | 无 |
| 3 | 音乐 / 视频 / B 站 | Video + Audio | CVI `VideoBridge` 含 play/seek/stop/pause/resume/setRenderRect/startAudioPlayer/stopAudio/setAudioVolume… | **A** | 见 #4 的方法差 |
| 4 | 视频页细节 | Video | `tools_video` 用到 `getFrameSize`、`setRect`、`hasError`；CVI `VideoBridge` 无 `getFrameSize`（有 setRenderRect、getRenderGeometry） | **B/C** | JS 改字段名或补 2 个方法 |
| 5 | 网络请求 | Fetch + 端点 | CVI 有 `FetchBridge`；98 个 URL 全走 HTTP(S) | **A** | 无 |
| 6 | 离线词典 | 纯 JSON | `global-runtime` 读 `offline-dictionary` / `shota-offline-dictionary`；60 个 JSON 分片 | **A** | 无 |
| 7 | 翻译 | translation-service | 纯 JS + 网络；`pstore_license` 只用于在线更新检查 | **A** | 无 |
| 8 | 输入法 / 拼音 | Spell / RimeIme | app 18 方法 vs CVI 11 方法，缺 init/search/searchT9/setStateCallback/dumpDict/reload/debug；`tools_keyboard`、`apps_t2s_input` 在用 | **C** | 改名 + 补 3~7 个方法（或 JS 走内置拼音兜底） |
| 9 | 账号登录 / 用户信息 | `account_http`（AArch64 插件） | 仅导出 `custom_init_jsapis`；端点/头字段已还原；7 个 bundle 使用 | **C** | 用 SDK 写 ARM32 `libjsapi_account_http.so` |
| 10 | 商店授权 / 在线升级 | `pstore_license`（AArch64 插件） | 方法名 + `miniapp_cli install` 调用链已还原；3 个 bundle 使用 | **C** | 写 ARM32 版（只保留 7 个方法，去掉反调试） |
| 11 | AI 对话（Chaty） | `ChatyBridge`（AArch64） | 10 个方法；端点 `chat.1232rve.icu` / `tokenrouter.best`；4 个 bundle 使用 | **C** | JS 侧 fetch 轮询/SSE 改写，或写 ARM32 WS 模块 |
| 12 | 本地控制 HTTP（18090/18093） | `HttpServerBridge` | `desktop` 里 `startKbHttpServer`/`attachKbHttpServer`/`kbHttpRespond` 等；CVI `ShellBridge` 有 startLocalHttpServer 等能力 | **C** | 薄桩包装 Shell 的本地 HTTP，或 JS 改调 Shell |
| 13 | 相机预览 / 拍照 / 录像 | `CameraBridge` + `gst-launch-1.0 v4l2src` | `tools_camera` 含 gst 命令、openPreview/closePreview/capture/startRecord；CVI 无 CameraBridge；**上机：无 gst-launch，有 ffmpeg 4.4 与 8 个 `/dev/video*`** | **D** | CameraBridge 的 gst 管线不可用；只能重写 ARM32 相机模块改用 ffmpeg（先确认哪个 `/dev/video*` 是摄像头，见 §5.5） |
| 14 | 截屏 OCR | `adapter` + `offline-ocr.tar.gz` | 54 个 ELF 全 AArch64；包装脚本硬编码 aarch64 watchdog；`OCR_BUNDLE_INVALID` 兜底；**上机：glibc 2.23，tesseract 需 2.36；但设备有 `libyocr.so` 2.7MB + `libYoudaoStitch.so` + `libcapt.so`** | **D** | 包内 tesseract 不可用；可选写 ARM32 wrapper 调 `libyocr.so`（需逆向接口，L）或放弃（见 §5.4） |
| 15 | McFast（tile/sprite 渲染） | `McFastBridge` | JS atom 0 命中，7 个方法全未调用 | **无影响** | 忽略 |

---

## 五、逐项分析与替代方案

### 5.1 账号 `account_http`（C，工作量 S）

**现状**：AArch64 16 KB 插件，只导出 `custom_init_jsapis`；JS 通过 `require('account_http')` 使用（7 个 bundle）。

**做法**：用 `vendor/penosext-miniapp/jsapi` 的 SDK（`JS_NewCModule`/`JS_AddModuleExport`/`JS_NewCFunction2` + libcurl）
写 ARM32 版 `libjsapi_account_http.so`，注册模块名 `account_http`，实现 `AccountRequest` 与上述端点。
依赖 `libcurl.so.4`（`vendor/penosext-versioninfo/extracted/lib/libcurl.so` 与设备 7.77.0 一致）。

**风险**：登录态字段（`X-Auth-Session`、`New-Api-User`）的语义需从 JS 调用处反推；不改 JS 的前提下方法签名必须对齐。

### 5.2 商店授权 / 在线升级 `pstore_license`（C，工作量 M）

**现状**：537 KB AArch64，7 个方法；含反调试；升级走 `miniapp_cli install`。

**做法**：ARM32 重写，只保留 `checkUpdate` / `applyUpdate` / `decryptContent` / `clearCache` /
`getSponsors` / `setSponsors` / `clearSponsors`，反调试与反篡改全部去掉。
更新协议与 `docs/PStore设备端接口逆向.md` 同源（`/api/device/software`、`/api/device/download/<token>`）。

**风险**：`decryptContent` 的密钥/算法需从二进制提取或改为直通；授权校验（`license`）若服务端强校验，
可能只能做到「在线升级可用、授权状态固定」。

### 5.3 AI 对话 `Chaty`（C，工作量 M）

**现状**：app bridge 的 `ChatyBridge` 10 个方法，含 `send`、`request`、`setEventCallback`、`updateActivityStatus`；
CVI 库**没有**该类，但库内含 `WebSocketSession` 实现（35 处字符串）。

**两条路**：
1. **JS 侧改写（推荐先试）**：`account-runtime` / `apps_fusion` / `tools_account` 改用 `Fetch` 轮询或 SSE，
   避开 WS；不动原生库。
2. **ARM32 模块**：以 `WebSocketSession` 为基座补 `ChatyBridge`，工作量大于路线 1，但不用改 JS。

**风险**：若 AI 接口强依赖 WS 推送，路线 1 可能只能做「非流式回复」。

### 5.4 截屏 OCR（D，工作量 L 或不建议）

**现状（上机已确认）**：包内 tesseract 5.3.0 全家桶是 **AArch64 + Debian bookworm glibc 2.36**；
S6 实测 **glibc 2.23**，`/usr/bin` 没有 tesseract，`libstdc++` 也不在 `/usr/lib` → **包内 OCR 不能执行**。
包装脚本 `shota-tesseract-ocr` 硬编码 `--probe`、25 秒 watchdog、`/userdisk/shota-offline/ocr` 路径。
JS 侧 `adapter` 已写好降级：`native_ocr_unavailable`、`tesseract_bundle_missing`、`OCR_BUNDLE_INVALID`。

**但 S6 不是「没有 OCR」**：`/oem/YoudaoDictPen/output/libs` 实测有原厂 ARM32 库
`libyocr.so`（2,745,132 B）、`libYoudaoStitch.so`（523,024 B）、`libcapt.so`（8,941,004 B），
以及 `libcviruntime.so` / `libcvikernel.so`、`libopencv_ml/objdetect 3.2`。这些是原厂自有 API，
不是 tesseract CLI，也不是 `libjsapi_*.so`；app 自描述字符串也提到 `libyocr/libYoudaoStitch`（在 VM 里被桩化）。

**三条路**：
1. **放弃（推荐）**：删 `assets/offline-ocr.tar.gz`，包体从 45.7 MB 降到 ~15.9 MB（试移植包已验证可装）。
2. **写 ARM32 wrapper 调 `libyocr.so`**：把 `shota-tesseract-ocr` 的契约（`--probe` / `<图片路径>` → TSV）
   用 `libyocr` 重新实现；需逆向 `libyocr` 的调用约定（符号/参数/返回值）与模型加载方式，工作量 L，
   且输出格式要与 `adapter` 的 TSV 解析对齐。
3. **换 ARM32 tesseract**：自行交叉编译 tesseract + leptonica + 依赖（工具链在，但依赖树大，且设备无 libstdc++），
   不如路线 2 现实。

### 5.5 相机 `Camera`（D，上机已确认缺 gst）

**现状**：`CameraBridge` 10 个方法，内部拼 `gst-launch-1.0 v4l2src device=…`、`hflip,vflip,setsar=1`、
`capture` 写文件、`startRecord`/`stopRecord` 录像；JS `tools_camera` 直接依赖这些。

**上机结果**：`/usr/bin` **没有 `gst-launch-1.0`、没有 `v4l2-ctl`**，只有 `ffmpeg`（4.4，已知 `--disable-outdevs`，
无 fbdev 输出，见 `docs/PenBili播放失败诊断与方案.md`）；`/dev/video100,102,103,104,105,106,107,109` 共 8 个节点，
其中 `video109` 是 PenChat 的笔尖扫描节点。

**结论**：`CameraBridge` 的 gst 管线在 S6 上**直接不可用**；想恢复相机只能重写 ARM32 模块改用 ffmpeg
（抓帧写文件可行；预览需另找渲染路径，因为 ffmpeg 无 fbdev 输出），且要先确认 8 个节点里哪个是摄像头。
工作量 M/L，建议放到路线 3 最后。

### 5.6 输入法（C，工作量 S~M）

**现状**：CVI `RimeImeBridge` 11 方法，缺 7 个。`tools_keyboard` 需要 `init`、`search`、`setStateCallback`；
`apps_t2s_input` 需要 `init`、`searchT9`、`dumpDict`、`setStateCallback`。app 自带降级文案。

**做法**：改 7 字节把模块名 `RimeIme`→`Spell`（`docs/输入法修复说明.md`），先跑起来看哪些调用落到兜底；
再按需补 `init`（空实现或 `start` 别名）、`search`（`searchT9` 同族）、`setStateCallback`（保存回调并在
`processKey` 结果后触发）。`dumpDict`/`reload`/`debug` 可空实现。

**风险**：`setStateCallback` 若未触发，键盘候选栏不刷新；需真机确认降级文案是否可接受。

### 5.7 本地控制 HTTP（C，工作量 S）

**现状**：`desktop` 起 `127.0.0.1:18090`（`/mc` `/clip` `/gl`）与 `18093`（`/lmc`），
通过 `HttpServer.start/stop/respond/setEventCallback` 与外部（控制面板、键盘）通信。

**做法**：CVI `ShellBridge` 已有 `startLocalHttpServer`/`stopLocalHttpServer`/`getLocalHttpServerInfo`/
`onHttpClientStart`/`onHttpClientFinish`/`readFileChunkBase64Async`，可写一个薄 ARM32 桩把
`HttpServerBridge` 的 5 个方法映射到 Shell 的本地 HTTP；或 JS 改调 Shell 接口（B）。

**风险**：`respond` 的异步回包语义需对齐。

---

## 六、决策建议（三条路线）

| 路线 | 内容 | 能恢复的功能 | 工作量 |
|---|---|---|---|
| **路线 1：最小可用** | 换 CVI 库 + 补 `props: {}` + 删 OCR 包 + 改名 `Spell`（先不补方法） | 桌面、计算器、设置、文件、阅读器、音乐、视频、B 站、小说、离线词典、网络请求；输入法/账号/商店/AI/相机/OCR 降级 | **S** |
| **路线 2：主体完整** | 路线 1 + 补 `account_http`、`pstore_license`、Spell 缺方法、HttpServer 薄桩 | 加上账号登录、在线升级/赞助、完整键盘、本地控制面板 | **M** |
| **路线 3：追核心能力** | 路线 2 + Chaty（JS 改写或 WS 模块）+ 相机（改用 ffmpeg 重写）+ OCR（写 wrapper 调 `libyocr` 或放弃） | 接近原版；相机/OCR 需自研 | **L** |

建议先走 **路线 1** 上机拿到真实启动日志，再按报错决定路线 2 的优先级。

---

## 七、上机确认状态

已由附录 A 回填的项：

| 项 | 结果 |
|---|---|
| 相机 gst/v4l2 | **已确认：无 gst-launch、无 v4l2-ctl，只有 ffmpeg 4.4；有 8 个 `/dev/video*`** → CameraBridge 直接不可用（§5.5） |
| OCR | **已确认：设备 glibc 2.23，无 tesseract；但设备有 `libyocr.so` 等原厂库** → 包内 OCR 不可执行，可改写 wrapper（§5.4） |
| 依赖库 | **已确认：`/usr/lib` 有 libcurl 7.77.0、libsqlite3、libcviruntime；未见 libstdc++** |

仍需上机确认的项：

| 项 | 静态结论 | 上机怎么确认 |
|---|---|---|
| 换库后能否启动 | **已确认：计算器页可进**（v1）；桌面黑屏已定位为 `account_http`/`pstore_license` 顶部 import 失败，v2 已补 ARM32 库（待验） | 装 v2 后看桌面是否渲染、设置页是否可进 |
| 缺 `account_http`/`pstore_license` 的影响 | **已确认：不是启动崩，而是「顶部 import 的页面整页黑屏」**（desktop / tools_settings / apps_fusion / apps_penchat / apps_timetable / tools_account / tools_donation）；v2 已用 ARM32 库替换 | 装 v2 后确认桌面可进 |
| 输入法降级程度 | 缺 7 方法，会走兜底 | 打开键盘看候选栏、`console.warn` |
| HttpServer 替代 | Shell 有本地 HTTP 能力，但未验证可替代 | 看 `18090/18093` 是否被占用、控制面板是否可用 |
| 视频 `getFrameSize` | CVI 库无此方法 | 打开视频页看是否报错 |
| 相机节点识别 | 8 个 `/dev/video*` 中哪个是摄像头未知 | 附录 A 追加命令 6 |

---

## 附录 A：设备侧只读取证命令（在 Windows 侧执行）

前 5 条已于 2026-12-25 执行，结果见 §3.9；第 6 条为后续可选。

```bash
# 1. 相机相关：有没有 gst-launch / v4l2 工具
adb shell "ls /usr/bin | grep -E 'gst-launch|tesseract|ffmpeg|v4l2'"

# 2. 有没有 video 节点
adb shell "ls /dev/video* /dev/video-* 2>/dev/null"

# 3. 设备输出目录里的库（对照 CVI 库名/版本）
adb shell "ls -l /oem/YoudaoDictPen/output/libs | head -50"

# 4. 系统库版本（glibc / libstdc++ / curl / sqlite / cviruntime）
adb shell "ls /usr/lib | grep -E 'libstdc|libcurl|libsqlite|libcviruntime'"

# 5. 设备 glibc 版本（判断 tesseract 依赖可行性）
adb shell "/lib/libc.so.6 2>/dev/null | head -2"

# 6. 可选：识别摄像头节点（只读，不改设备）
adb shell "for d in /dev/video1*; do echo == \$d; ffmpeg -f v4l2 -list_formats all -i \$d 2>&1 | head -3; done"
```

## 附录 B：复现分析

```bash
python3 tools/analyze/zhengchi_deep_port.py \
  ".uploads/5c7cf921-e264-485e-8842-571d775ce4e6_証呔APP-3.4.0-arm64.amr"
# 输出：work/zhengchi_deep/analysis.json + 终端摘要
# 可加 --cvi <其他库> 对比不同 CVI 库；--json <路径> 改输出位置
```

分析器只读源包，不写包、不落盘解包。
