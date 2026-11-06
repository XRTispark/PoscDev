# PenBili-rk3566.amr 分析报告

> 分析时间：2026-11-06　文件：`releases/x7p/PenBili-rk3566.amr`
> 对比基线：设备上已装的 PenBili 2.3.0（appid `8002026091900004`）

## 一、这是什么包

**PenBili 3.5.4 的 RK3566（ARM64）版本**，不是 CVI 版，也不是之前分析的 2.3.0 的修补。

| 项 | 值 |
|---|---|
| appName | **PenBili** |
| version | **3.5.4** |
| appid | **`8002026110200001`**（全新 appid，与 2.3.0 的 `8002026091900004` 不同） |
| icon | `app_icon.png` |
| quickjs | `20200705`, bigNum=false |
| 包大小 | 222,549 B（0.21 MB） |
| ZIP 条目 | 25 |
| ZIP 完整性 | ✅ 全部 CRC 通过 |
| manifest BOM | 无 |

**appid 变了**：`8002026110200001`（2026-11-02 生成的号段）比 `8002026091900004` 新，
说明这是重新提审/重新分配的包，不是 2.3.0 的升级版本号。

## 二、完整性校验

**21 项 cert 全部通过**（size + md5 逐一匹配）：

| 类别 | 条目 |
|---|---|
| JS 字节码 | `app.js.bin`、`base-page-be64aea1.js.bin`、`diag.js.bin`、`index.js.bin`、`player-c3c4c12a.js.bin` |
| 原生库 | `libjsapi_httpjson.so`、`libjsapi_player.so`、`libjsapi_player2.so` |
| 图片 | `images/` 下 13 个 PNG |
| 图标 | `app_icon.png` |

ZIP 内有 3 项未被 cert 覆盖（正常，目录项 + 图标）：
`app_icon.png`、`images/`、`libs/`

## 三、三个原生库：全部 ARM64

| 库 | 大小 | 架构 | NEEDED 依赖 | 模块名 |
|---|---|---|---|---|
| `libjsapi_httpjson.so` | 16,200 | ELF64 AArch64 | libquickjs, libcurl, libc, libpthread | `httpjson` |
| `libjsapi_player.so` | 51,248 | ELF64 AArch64 | libquickjs, libc, libpthread | `player` |
| `libjsapi_player2.so` | **134,408** | ELF64 AArch64 | **libgstreamer-1.0, libgobject-2.0, libglib-2.0, libdrm, libquickjs**, ld-linux-aarch64 | `player2` |

### 重大变化：新增了 `player2.so`

这是 3.5.4 相比 2.3.0 **最大的结构变化**——多了一个 134 KB 的 GStreamer 播放后端：

```
player2.default.open    player2.default.pause   player2.default.resume
player2.default.seek    player2.default.status  player2.default.stop ...
```

它调用 **35 个 GStreamer API**，是一套完整的 GStreamer 管线：

| 能力 | 用到的 gst 函数 |
|---|---|
| 管线构建 | `gst_parse_launch`、`gst_parse_bin_from_description`、`gst_bin_add/remove` |
| 状态控制 | `gst_element_set_state`、`gst_element_get_state`、`gst_element_sync_state_with_parent` |
| 定位/时长 | `gst_element_seek_simple`、`gst_element_query_position`、`gst_element_query_duration` |
| 视频帧获取 | `gst_pad_add_probe`、`gst_pad_probe_info_get_buffer(_list)`、`gst_buffer_list_get` |
| 格式协商 | `gst_caps_get_structure`、`gst_pad_query_caps`、`gst_pad_link` |
| 错误处理 | `gst_message_parse_error`、`gst_bus_timed_pop_filtered` |

渲染走 **`libdrm.so.2`**（直接 DRM/KMS 输出，不是 framebuffer）。
日志开关是 `/tmp/pb2.enable`、日志文件 `/tmp/pb2.log`。

### `player.so` 仍然存在但更小了

| 版本 | `libjsapi_player.so` 大小 | API |
|---|---|---|
| 2.3.0（CVI） | 39,868（`arm-coco/`） | `player.open(input, startMs, durationMs, fps, audio, transpose, x,y,w,h)` |
| 2.3.0（另一个副本） | 45,936（`_1029717893`） | 同上 |
| **3.5.4（rk3566）** | **51,248** | `player.open`、`player.seek`（**`player.download` 已移除**） |

## 四、JS 层变化

### `player-c3c4c12a.js.bin`（47,016 B，新增）

调用的模块只有三个：`player`、`httpjson`、`Fetch`。

方法出现次数：

| 方法 | 次数 |
|---|---|
| `play` | 9 |
| `stop` | 5 |
| `pause` / `seek` | 3 / 3 |
| `close` / `open` | 2 / 2 |
| `resume` | 2 |
| `openSession` / `release` | 1 / 1 |

### `index.js.bin`：86,150 → **155,115 B（+68,965，涨了 80%）**

新增能力关键词命中：

| 关键词 | 次数 |
|---|---|
| `live` | **63** |
| `quality` | 9 |
| `1080` | 7 |
| `multi` | 2 |

**推断：3.5.4 新增了「直播（live）」功能与多清晰度选择**，这是 2.3.0 没有的。

### 其他文件变化

| 文件 | 2.3.0 | 3.5.4 |
|---|---|---|
| `app.js.bin` | 1140 | 1137 |
| `base-page` | `-dca68d51` (2171) | `-be64aea1` (2171) |
| `diag.js.bin` | 13542 | 13621 |
| `player-*.js.bin` | 31345 | 47016 |
| `images/` | 无 | 13 个 PNG（新增） |

## 五、能否在 CVI（S6P）上跑：**不能**

| 检查项 | 结果 |
|---|---|
| 包内 .so 架构 | **ELF64 AArch64** |
| CVI 设备架构 | **ELF32 ARM (armv7l)** |
| 直接加载 | ❌ 三个 .so 全部架构不符 |
| `ld-linux-aarch64.so.1` | ❌ CVI 只有 `ld-linux-armhf.so.3` |
| GStreamer 栈 | ❌ 需 ARM32 版 `libgstreamer-1.0` / `libgobject` / `libglib` |
| `libdrm.so.2` | ❌ 需 ARM32 版，且 CVI 的显示栈是 framebuffer 不是 DRM |

这与 [输入法修复说明.md](输入法修复说明.md) 里记录的「不可移植类型」完全吻合：
**全部为 ARM64 原生库、且依赖完整 GStreamer/DRM 图形栈** → 属于该文档中明确列为不可移植的情形。

**要让它跑在 S6P 上，需要：**
1. 从源码重新交叉编译 `libjsapi_player2.so` 为 ARM32，并链接 ARM32 版 GStreamer
2. 把 DRM 渲染改成 CVI 的 framebuffer 渲染（loli 的 `VideoBridge` 就是这么做的）
3. `libjsapi_player.so` 与 `httpjson.so` 同样需要 ARM32 重编

## 六、结论

| 问题 | 答案 |
|---|---|
| 这是什么？ | PenBili **3.5.4**，RK3566(ARM64) 版，新 appid `8002026110200001` |
| 完整性？ | ✅ 完好，21 项 cert 全过 |
| 相比 2.3.0 变化？ | 新增 **`player2.so`（GStreamer+DRM 播放后端）**、新增 `images/`、index.js **+80%**、新增 live/直播与多清晰度 |
| 能装 S6P 吗？ | ❌ 不能。全 ARM64，依赖 GStreamer/DRM，CVI 无对应运行时 |
| 与之前「移植 loli 播放器」的关系 | **无关**。这是 PenBili 自己的新版，不是 loli 的组件 |

## 七、值得注意的一点

这个包放在 `releases/x7p/`（x7p = X7P，RK-GST/ARM64），**分类是对的**——
它的确是 ARM64 包，属于 X7P 可用的版本。

如果目标是「让 PenBili 在 S6P 上有更好的播放能力」，**这个 3.5.4 包提供了很好的参考**：
它的 `player2.so` 走的 GStreamer 路线，而 loli 的 `VideoBridge` 走的是 ffmpeg + framebuffer 路线。
loli 那条路才是 CVI 上验证可用的。
