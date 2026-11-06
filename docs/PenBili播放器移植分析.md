# PenBili 播放器移植分析（loli VideoBridge → PenBili）

> 时间：2026-11-06　设备：S6P 词典笔（CVI cv182x / Buildroot / armv7l）

## 一、两个应用的定位

| 项 | PenBili | loli v2.0.89 |
|---|---|---|
| appid | `8002026091900004` | `8001687764241341` |
| 版本 | 2.3.0 | 2.0.89 |
| appName | PenBili | 计算器 |
| 包体积 | 约 2.6 MB | 约 14.2 MB |
| 原生库 | `libjsapi_player.so`（39.8 KB）+ `libjsapi_httpjson.so`（15 KB） | `libjsapi_bridge.so`（**10.3 MB**，单体） |
| 播放器实现 | 独立专用播放器 | 编译进 bridge 的 `VideoBridge` |

**关键结构差异**：PenBili 是「小而专」——播放器、HTTP 各自独立成库；
loli 是「大而全」——把所有能力（Video / Audio / Files / Shell / Fetch / RimeIme / Dbase）塞进一个 10.3 MB 的库。

## 二、两侧播放器接口对照

### PenBili 需要的（`getPlayerModule()` 取到模块后调用）

```
openSession  open  pause  resume  seek  stop  release
pauseRender  resumeRender  writeDm  redraw  info
download  downloadStatus
```

原生库字符串里的方法签名：

```
player.open(input, startMs, durationMs, fps, audio, transpose, x, y, w, h[, audioDevice])
player.seek(positionMs)
player.download(input, audioInput, outputPath[, userAgent, referer])
```

### loli 提供的（`Video` 模块，注册表 @0x516414）

```
getInfo  setPlaybackRate  startRecord  stopRecord  getRecordInfo
playAudio  pauseAudio  resumeAudio  seekAudio  getAudioInfo
isAudioPlaying  setAudioVolume  setMuted  setRotate  setScaleMode
setAudioTrack  setLogLevel  getLogLevel  getProxyUrl  pollMediaKeys
setUseCanvasPlayer  setCacheBeforePlay  setRenderBuffer  getFrameCounter
setRenderRect  getRenderGeometry  setRenderViewport
```

### 结论：**14 个方法，0 个匹配**

| PenBili 需要 | loli 是否提供 |
|---|---|
| `openSession` | ✗ |
| `open` | ✗ |
| `pause` / `resume` | ✗（loli 是 `pauseAudio` / `resumeAudio`，且只作用于音频轨） |
| `seek` | ✗（loli 是 `seekAudio`） |
| `stop` | ✗ |
| `release` | ✗ |
| `pauseRender` / `resumeRender` | ✗ |
| `writeDm` / `redraw` | ✗（loli 是 `renderDanmakuFrame` / `configureDanmakuOverlay`） |
| `info` | 部分（`getInfo` 语义不同） |
| `download` / `downloadStatus` | ✗ |

**两侧是完全不同的两套播放器模型**：

- PenBili：**会话式**（openSession → 拿会话句柄 → 在会话上 seek/pause），渲染由 JS 侧 `writeDm`（写 DisplayMatrix）驱动，绘图在 JS 画布
- loli：**命令式**（直接 play/seek/stop + `setRenderRect` 指定原生渲染矩形），渲染走原生 `renderThreadFn` + framebuffer，弹幕由原生合成

## 三、已尝试的移植路径与结果

### 路径 A：只改模块名（`Video` → `player`）

```python
# loli 库 @0x516414:  NUL NUL "Video" NUL NUL NUL "getInfo"
# 改为:               NUL NUL "player" NUL NUL   "getInfo"
```

- ✅ **技术上可行**：`Video`(5 字节) + 3 个 NUL = 8 字节区间，`player`(6) + 2 个 NUL 正好填满，**文件大小不变**
- ✅ 无指针字面量引用该地址（PC 相对寻址），与输入法修复（`RimeIme`→`Spell`）同一模式
- ✅ 实测改写 6 个字节，md5 `dfe6c865…` → `365c27f0…`
- ❌ **但调用会失败**：PenBili 调 `player.openSession`，loli 根本没有这个方法 → `TypeError`

### 路径 B：两个播放器并存

- ❌ **模块名冲突**：PenBili 原 `libjsapi_player.so` 与改名的 loli 库都注册 `player`，谁先加载谁赢，不可控
- 需移除原库，但 PenBili 的一切播放逻辑都依赖原库语义，移除即失效

## 四、结论：仅换库不可行，需要写适配层或改 JS

要做到「把 loli 播放器移植进 PenBili」，只有三种真正可行的方式：

| 方案 | 做法 | 工作量 | 风险 |
|---|---|---|---|
| **① 原生适配库**（推荐） | 写一个 `libjsapi_player.so` 的替代实现，内部把 `openSession/seek/pause/...` 翻译成 loli `Video.play` / `seekAudio` / `setRenderRect`，注册名仍为 `player` | 中（需交叉编译 ARM32 + 链接 jqutil/QuickJS） | 需重建整个渲染模型：PenBili 的 JS 画布 vs loli 的原生矩形渲染，语义差异大 |
| **② 改 PenBili JS** | 反编译 PenBili 字节码 → 改造成直接调 `bridge.Video` → 重新编译成 `.js.bin` | 高（需反编译 QuickJS 字节码，仓库里编译实验 v3–v10 都未完全跑通） | 84 KB 的 index.js 改动面大 |
| **③ 混合：保留 PenBili 播放器，只移植 loli 的「增强能力」** | 不换播放器，把 loli 独有的能力（弹幕渲染、代理服务器、倍速、音频设备列表、媒体键）以**独立模块**（如 `bridge.Video` 里的 `getProxyUrl` / `setPlaybackRate` / `pollMediaKeys`）暴露给 PenBili 调用 | 中 | 最低——不动 PenBili 现有播放链路 |

## 五、已产出的文件

| 文件 | 说明 |
|---|---|
| `releases/port/PenBili_player.2.3.0.amr` | 按路径 A 构建的实验包（2.77 MB，11 条 cert 全过，loli 库已改名 `player`） |
| `work/analysis/penbili/a/` | PenBili 2.3.0 完整解包（11 文件） |
| `work/analysis/loli2089/a/` | loli v2.0.89 完整解包（171 文件） |
| `libs/installed_cvi_v2089.so` | 从设备拉取的 loli 10.3 MB 桥接库 |

> **该实验包不建议直接安装**：模块名冲突 + 接口不匹配，装上后 PenBili 的播放功能会报错，
> 且会覆盖设备上可用的 PenBili 2.3.0。

## 六、关于「appid+1」

实测确认：`8001687764241341`（loli）+ 1 = **`8001687764241342`**，设备上确实装着该 appid
（appName「计算器」，v1.17.10，桥接库 `libjsapi_bridge_1145252208.so`）。

但按最新确认，本次移植**以 PenBili 自身为宿主，appid 保持 `8002026091900004` 不变**，
不使用 appid+1 作为目标。
