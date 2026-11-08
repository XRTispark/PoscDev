# loli 上游调查结果 —— 结论：不是服务器问题，是登录态丢失

> 时间：2026-11-08　设备：S6P（CVI cv182x）

## 一、先纠正一个常见误判

「loli 的 B 站接口已不能使用」这个描述容易让人以为是**服务端停服/接口下线**。
实测结果是：**服务端全部在线，只是本机没有登录凭证。**

| 探测项 | 结果 |
|---|---|
| `ping api.loliyc.com` | 通，189.24.69.130，**49 ms** |
| `https://api.loliyc.com/` | **HTTP 200**，返回 `{"message":"Hello World"}`，0.66 s |
| `https://auth.loliyc.com` | **HTTP 200**，1.52 s |
| `https://api.loliyc.com/bili/recommend` | **HTTP 401** ← 关键 |
| `https://api.loliyc.com/bili/hot` | **HTTP 401** |
| `https://api.loliyc.com/bili/video/url` | **HTTP 401** |
| 带 `X-Device-Token` 重试 | 仍是 **401** |

401 的响应体说得很直白：

```json
{"code": 40100, "message": "请先登录哦，LoliAPP 主页登录后自动生效", "data": null}
```

## 二、根因：登录会话是 null

设备上 `/userdisk/loli/datas/` 里的关键文件：

| 文件 | 内容 | 含义 |
|---|---|---|
| `sys_login_session.db` | **`null`** | ← **未登录，这是 401 的直接原因** |
| `sys_upstream_list.db` | **`[]`** | 上游列表为空（见下文） |
| `ob_device_token.db` | `"u5ZTUgMRyItsFmiQYzzkJzHz74ud3LTwl97BxbESvMI"` | 设备令牌（有，但不足以鉴权） |
| `ob_account_session.db` | `{"accountId":"acct_NZ3XDSXBubWS","baseUrl":"https://qq.tesbin.top:10002",...}` | **QQ 机器人的会话，不是 loli 主账号** |
| `bili_credentials.db` | 367 B | B 站凭证（存在） |

`app.js.bin` 里有 `doAutoLogin` 和 `sys_login_session` —— **loli 设计上会自动登录**，
当前自动登录没有成功，会话保持 null。

## 三、关于「调整上游」这条思路的可行性评估

### 3.1 loli 确实有一个 upstream 配置项，但它是死的

`sys_upstream_list.db` 内容为 `[]`，文件 2 字节。
但扫描全部 48 个 `.js.bin`，**`upstream` 一词出现 0 次**。

→ 这个文件是**历史版本遗留**，当前 loli 版本（2.0.89）不读它。
**改它不会生效。**

### 3.2 loli 的接口基址是硬编码的

`api.loliyc.com` 硬编码在 **11 个 js.bin** 里：

```
app.js.bin, apps_assis.js.bin, apps_chaty.js.bin, apps_webui.js.bin,
base-ea6911e5.js.bin(10处), desktop.js.bin, other-3abaa0d6.js.bin,
qqbot-bf7b1b93.js.bin, safemod.js.bin, tools_keyboard.js.bin, tools_video.js.bin
```

`tools_video.js.bin` 里是 `@8231` 处的字符串常量，附近有 `getBiliApiBase` 函数。

**要换上游，得改 11 个已编译的字节码常量，且要保证长度/结构不破坏。**
技术上可行（字符串原地等长替换），但：
- 换到哪个上游？必须有一个**实现了同样 API 契约**（`/bili/recommend`、`/bili/video/url`、
  `/bili/video/danmaku/`、`/bili/search`、`/bili/hot`、`/bili/up/videos` 等）的服务
- 而且该服务不需要 loli 的登录鉴权

现成的候选**不存在**。PenBili 用的是 `api.bilibili.com` 直连 + 自己实现 wbi 签名，
**API 契约与 loli 完全不同**（loli 要的是自家后端的聚合格式）。

### 3.3 结论

**「调整上游」不能解决问题**，因为：

1. 上游服务器本身没坏（200/49ms）
2. 真正缺的是**登录凭证**（401）
3. loli 的 upstream 配置项是死代码
4. 换成任何第三方上游都需要重新实现整套聚合 API
5. loli 的直连 B 站你自己也确认失效了

## 四、真正可走的三个方向

### 方向 1：恢复 loli 的登录态（成本最低，效果最好）

既然服务器活着、`auth.loliyc.com` 200、`doAutoLogin` 存在，
**只要有 loli 账号，在 loli 主页登录一次，`sys_login_session.db` 就会写入会话，
B 站接口立刻恢复**，而且是用 loli 自己的播放器（横屏问题天然解决）。

需要你提供：**loli 账号**（有的话直接在设备上打开 loli 主页登录即可，我可以验证接口是否恢复）。

这是最短路径 —— **一次登录，两个问题全解决**（接口 + 播放）。

### 方向 2：让 loli 借用 PenBili 的接口链路

在 loli 的 JS 侧改数据源，让 loli 调 PenBili 那套 `api.bilibili.com` 直连 + wbi 签名。
问题：
- 要改 loli 的 `apps_bilis.js.bin` / `tools_video.js.bin`（字节码）
- 要在 QuickJS 里实现 wbi 签名（`wbi` 需要 `img_key`/`sub_key` 混合密钥，算法已知）
- loli 的 `Video.play` 接受的是**最终直链**，所以只要拿到直链就能播

**这是技术上可行的**，而且能同时解决「接口」和「横屏播放」——
因为拿到直链后交给 loli 播放器，旋转由它的 `setRotate` + `rotation=270` 处理。

工作量：中高（要写 wbi 签名 + 改 loli 的数据获取层）。

### 方向 3：外部程序取流 → 喂给 loli 播放器

不动 loli 的任何接口代码。用设备上的 `curl`/`python`（或 PC 侧）直接调 B 站 API 拿直链，
把结果写进 loli 能读的地方（`desktop_play_queue.db` 或 `bili_local_videos.db`），
再用 `miniapp_cli start 8001687764241341 --tools_video` 带参播放。

**优点**：完全绕开 loli 的接口体系，也不需要登录 loli 账号。
**缺点**：需要自己实现 wbi 签名（B 站接口现在需要），并搞定参数传递。

## 五、顺带确认的两件事（对横屏问题很重要）

### loli 的横屏处理逻辑（`video_pipeline.db` 实录）

```json
{"logical": [5, 45, 470, 160], "native": [5, 45, 160, 470],
 "rotation": 270, "screen": [560, 170], "stage": "layout", "state": "ready"}
```

横屏视频在 560×170 竖屏上：逻辑矩形 470×160 → 原生矩形 **旋转后** 160×470，
`rotation: 270`。**这就是 PenBili 缺的那块**（它靠 JS 算 transpose，横屏算错）。

### loli 播放队列格式（`desktop_play_queue.db`）

```json
[{"platform":"qqmusic", "title":"...", "local_path":"/userdisk/loli/music/...",
  "is_local":true, "sourceType":"qqmusic", ...}]
```

说明 loli 支持**本地文件**和**带 play_url 的条目**直接播放。
→ 这对方向 3 很重要：**只要把直链塞进队列，loli 就能播**。

## 六、建议

**先试方向 1**。成本几乎为零：如果你有 loli 账号，在设备上登录一次，
我立刻验证 `/bili/recommend` 是否从 401 变 200。
一旦恢复，两个问题（接口 + 横屏播放）同时解决，且不需要动任何字节码。

如果没有 loli 账号，则走**方向 3**（不依赖 loli 账号，只借它的播放器），
我需要实现 B 站 wbi 签名来拿直链。
