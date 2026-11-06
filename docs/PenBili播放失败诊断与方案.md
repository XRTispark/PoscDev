# 现状诊断与解决方案：PenBili 播不了 / loli 接口挂了

> 时间：2026-11-07　设备：S6P 词典笔（CVI cv182x / Buildroot 2021.05 / armv7l 32-bit）

## 一、问题拆解

你描述的是**两个独立故障**，方向恰好相反：

| | B 站接口 | 视频播放 |
|---|---|---|
| **loli v2.0.89** | ❌ 已失效 | ✅ 正常 |
| **PenBili 2.3.0** | ✅ 可用 | ❌ 播不出 |

也就是说：
- **接口层**只有 PenBili 还有效（loli 的 `/bili/video/url` 等服务端已不能用）
- **播放层**只有 loli 有效（PenBili 的原生播放器在本设备上跑不起来）

这跟两个应用的技术选型直接相关——它们用了**完全不同的两条播放链路**。

## 二、根因（实测证据）

### 2.1 PenBili 的播放链路：独立 ffmpeg 子进程 + 独占 /dev/fb0

从 `libs/arm-coco/libjsapi_player.so`（39,868 B，ELF32 ARM）提取到的完整行为：

```
player.open(input, startMs, durationMs, fps, audio, transpose, x, y, w, h[, audioDevice])

内部：
  fork/exec /usr/bin/ffmpeg
    -hide_banner -loglevel error -nostdin
    -user_agent ... -headers "Referer: ..." -rw_timeout 15000000
    -probesize ... -analyzeduration ... -threads ...
    -ss <startMs> -i <input>
    -sws_flags fast_bilinear -pix_fmt <bgra/rgb32> -f rawvideo  → 管道
  渲染：
    直接写 /dev/fb0（fbBuffers / fbCurrentBuffer / pan 双缓冲翻页）
  音频：
    /usr/bin/aplay  或  /usr/bin/bluealsa-aplay -L
  弹幕：
    ffmpeg drawtext 叠加 /tmp/bili_dm%d.txt（HarmonyOS_Sans_SC 字体）
```

它的设计前提是：**这个播放器可以独占整块 framebuffer**。

### 2.2 loli 的播放链路：同进程内建渲染 + 按矩形区域绘制

`libjsapi_bridge.so`（10,366,516 B）里的 `VideoBridge`：

```
Video.play(...)
  renderThreadFn            ← 自有渲染线程
  renderFrameToRegion(buf,w,h)  ← 只画到指定的矩形区域
  setRenderRect / setRenderViewport / getRenderGeometry
  clearRegionOnAllPages / clearDanmakuOverlay
```

它**不独占屏幕**——只在自己那块矩形里画，弹幕也由原生合成。

### 2.3 为什么 PenBili 会失败

关键矛盾在这里：

| 事实 | 值 |
|---|---|
| fb0 几何 | `virtual_size=172,1120`　`stride=688`　`bpp=32`　mode `170x560p` |
| fb0 已被谁持有 | `/dev/fb0` 由 **miniapp 主进程（PID 143）** 持有 |
| 设备 ffmpeg | 4.4（Pineapple/CV1826 SDK 自编），**已 `--disable-outdevs`** |
| 设备 GStreamer | **不存在** |
| PenBili `/tmp` 日志 | `vp_player.log` / `vp_audio.log` / `vp_dl.log` **一个都没有** |

三条独立证据指向同一个结论：

1. **ffmpeg 被 `--disable-outdevs` 编译** → 它没有 fbdev 输出设备；
   而 rawvideo 管道输出到 `/dev/fb0` 需要由播放器自己 `mmap` + `pan`，
   这在 miniapp 已持有 fb0 的情况下会与主渲染冲突（抢帧/黑屏/只出第一帧）。
2. **`/tmp/vp_*.log` 全空** → 连 ffmpeg 子进程都没成功拉起过，
   说明 `player.open` 在参数校验或 fb 映射阶段就返回了错误（`PLAYER_FB_FAILED` / `PLAYER_FFMPEG_FAILED`）。
3. **设备无 GStreamer** → 3.5.4 的 `player2.so` 那条路在本设备上也走不通（它 NEEDED `libgstreamer-1.0.so.0` + `libdrm.so.2`）。

> 换句话说：PenBili 的播放器是**为"独占屏幕"的 Android/RK 环境写的**，
> 放到 CVI 这个"主进程一直持有 fb0、小程序只能画矩形"的环境里，必然失败。

### 2.4 为什么 loli 能播

loli 的 `VideoBridge` 是**原生编译进 CVI 环境**的：它知道 CVI 的 fb 是双缓冲、
知道要用 `renderFrameToRegion` 往页面矩形里画、弹幕自己合成。
它没有任何"fork 外部 ffmpeg"的行为。

## 三、方案

核心思路：**接口用 PenBili，播放用 loli**。

### 方案 A（推荐）：PenBili 解析 → 交给 loli 播放

```
PenBili                     loli
┌──────────────┐           ┌──────────────┐
│ 取 playurl    │           │ tools_video  │
│ (接口仍可用)  │──URL────▶│ VideoBridge  │
│              │           │ 原生渲染      │
└──────────────┘           └──────────────┘
```

**可行性已核实**：
- loli 的 `tools_video` 页面**支持直接吃 URL**——`isBiliVideoUrl` / `shouldUseLocalProxy` /
  `buildLocalProxyPath` / `__video_proxy__` / `127.0.0.1` 代理逻辑都在
- 它也支持本地路径（`isLocalVideoPath`，形如 `/userdisk/My/a.mp4`）
- `$falcon.navTo` 可用于跨应用跳转（loli 自己就用 `falcon://8001661999525016/index` 跳系统视频）
- `miniapp_cli start {appId} --{page}` 可从外部指定页面进入

**实现方式**（不改任何字节码，最小侵入）：

1. **loli 侧已具备被调用的入口（已从字节码确认）**

   `tools_video` 通过 **`loadOptions`** 接收参数，键名是 **`path` + `title`**：

   ```
   pages/tools/video.vue → tools_video
   loadOptions → { path, title, embedded, inlineRect, renderHole, handler, ... }
   $falcon.navTo(tools_fmpeg / $page, { path, title })
   ```

   页面内还有 `getVideoPath()` / `getVideoTitle()` 两个取值函数。
   视频地址走 `videoPath` / `playVideoPath`，页面名注册为 `tools_video`。

2. **PenBili 侧只需在拿到 playurl 后转交**
   PenBili 的 `index.js.bin` 已经产出直链（`parseDashResponse` / `pickStreamUrl` /
   `validateStreamUrl` 都在），把它拼进 `navTo` 的 `{ path, title }` 即可。

3. **两种落地形式**
   - **轻量**：改 PenBili 的 `index.js` 里"播放"那一步，从 `player.open(...)`
     换成 `$falcon.navTo('tools_video', { path: url, title: title })`
   - **零字节码**：新增一个极小的包装页（`bridge.js.bin`），PenBili 跳到它，
     它再 `navTo` 到 loli

   > 前者需要重编 PenBili 的字节码（155KB 的 index.js 里只需改一两处调用）；
   > 后者需要新增一个页面并让 PenBili 指过去——同样要动字节码。

   **结论：PenBili 侧无论如何都要动一次字节码**，但改动量极小（改一处调用 / 加一个页面）。

4. **PenBili 保留自己的接口能力**，只把"播放"这一步转交出去。

> 这是**唯一一条既复用 PenBili 有效接口、又复用 loli 有效播放器**的路，
> 且不改动两边任何原生库。

### 方案 B：给 PenBili 换播放后端（工作量大）

把 loli 的 `VideoBridge` 能力包装成一个注册名为 `player` 的原生库，
让 PenBili 的 `player.open/seek/pause` 直接落到 loli 的 `play/seekAudio/setRenderRect`。

- 需要交叉编译 ARM32 原生库（链接 `jqutil_dist` / QuickJS）
- 需要把 PenBili 的"会话式"接口翻译成 loli 的"命令式"接口
- 需要重建渲染模型：PenBili 期望独占 fb0，loli 只能画矩形
- **风险**：PenBili 的 JS 还依赖 `pauseRender` / `resumeRender` / `writeDm` / `redraw`，
  这些在 loli 侧没有等价物，需要自己实现

工作量与风险都远高于方案 A。

### 方案 C：不改包，改用系统视频播放器

loli 里已有一条兜底路径 `openSystemVideoPlayer` → `falcon://8001661999525016/index`
（appid `8001661999525016` = 设备自带的「视频播放器」2.7.1）。

让 PenBili 也跳到这个系统播放器，把解析出的 URL 传过去。
**优点**：完全不动原生库；**缺点**：系统播放器的能力/兼容性未知，且它可能同样有 fb0 独占问题。

## 四、建议

**优先做方案 A**，理由：

| 维度 | 方案 A | 方案 B | 方案 C |
|---|---|---|---|
| 改动面 | 改 PenBili 一处调用 / 加一个小页 | 重编原生库 | 改跳转目标 |
| 复用 PenBili 接口 | ✅ 全部 | ✅ 全部 | ✅ 全部 |
| 复用 loli 播放器 | ✅ 全部 | ✅ 全部 | ❌ 用系统播放器 |
| 风险 | **低** | 高 | 中（系统播放器未知） |
| 字节码改动 | 极小（1 处调用） | 无 | 极小 |

## 五、落地前仍需实测的两点

1. **loli `tools_video` 对直链的处理**
   已确认它接收 `{ path, title }`，且含 `isBiliVideoUrl` / `shouldUseLocalProxy` /
   `__video_proxy__` 代理逻辑，说明它**预期能直接吃 B 站直链**（会自己起本地代理绕过 Referer 限制）。
   但"传直链能否真的播放"必须在设备上实测一次。

2. **跨应用 `navTo` 带参**
   loli 内部用 `$falcon.navTo(tools_fmpeg, { path, title })` 做同应用跳转；
   **跨 appid 跳转并带参**（PenBili → loli）尚未实测，需验证 `$falcon.navTo`
   是否支持指定目标 appid，或只能用 `falcon://<appid>/<page>` 形式（该形式不带参）。

   > 若跨应用带参不可行，则退化为：PenBili 把直链写入一个约定路径的文件
   > （如 `/userdisk/loli/play_queue.json`），再由 loli 页面读取。
   > loli 有 `Files` / `Datas` / `Dbase` 模块，读写文件与数据库能力都在。

这两点确认后，方案 A 的具体实现就可以定下来。

## 六、附：设备侧硬约束（供后续开发参考）

| 项 | 值 |
|---|---|
| framebuffer | `/dev/fb0`，`172x1120`，`bpp=32`，`stride=688`，双缓冲 |
| fb0 持有者 | miniapp 主进程（PID 143），**小程序不能独占** |
| ffmpeg | 4.4，`/usr/bin/ffmpeg`，**`--disable-outdevs`**（无 fbdev 输出） |
| GStreamer | ❌ 不存在（只有 Buildroot 的 gst 相关库缺失） |
| 音频 | `/usr/bin/aplay`、`/usr/bin/bluealsa-aplay` |
| 网络 | ✅ `api.bilibili.com` 可 ping（183.131.147.30，12ms） |
