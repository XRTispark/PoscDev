# 方向 3 执行记录：外部取流 → loli 播放器

> 时间：2026-11-08　前提：无 loli 账号

## 一、结论先行

**取流这一半已经完全跑通，喂给 loli 这一半卡在「无法外部带参调起 tools_video」。**

| 环节 | 状态 |
|---|---|
| 设备直连 B 站 API | ✅ 可用（`code:0`） |
| 获取 wbi 密钥（未登录） | ✅ 拿到 `img_url` / `sub_url` |
| **wbi 签名取 playurl** | ✅ **`code:0`，拿到直链** |
| **直链下载** | ✅ **HTTP 200，14,403,232 字节真实 mp4** |
| 视频规格 | 1280×720 h264（未登录画质上限，正好是横屏素材） |
| 交给 loli 播放 | ❌ `miniapp_cli start ... --tools_video` 无法带参 |

## 二、跑通的部分：完整取流链路

### 2.1 未登录也能拿 wbi 密钥

```
GET https://api.bilibili.com/x/web-interface/nav
→ {"code":-101,"message":"账号未登录",
   "data":{"isLogin":false,"wbi_img":{
     "img_url":"https://i0.hdslb.com/bfs/wbi/7cd084941338484aae1ad9425b84077c.png",
     "sub_url":"https://i0.hdslb.com/bfs/wbi/4932caff0ff746eab6f01bf08b70ac45.png"}}}
```

虽然 `-101` 未登录，但 **wbi 密钥照样下发**。

### 2.2 wbi 签名算法（已实现在 `tools/bili_fetch.py`）

```python
MIXIN_KEY_ENC_TAB = [46,47,18,2,53,8,...]   # B 站前端固定混淆表（64 项）
mixin_key = ''.join((img_key+sub_key)[i] for i in TAB)[:32]
wts = int(time.time())
query = urlencode(sorted(params))
w_rid = md5(query + mixin_key)
```

请求：
```
GET https://api.bilibili.com/x/player/playurl
    ?bvid=...&cid=...&qn=80&fnval=4048&fnver=0&fourk=1&platform=html5
    &wts=<ts>&w_rid=<sign>
```

### 2.3 实测结果

```
视频: 【...】  (BV1ZCeb6NEyM)
  aid=117297083581589 cid=42027451985 duration=206s
playurl code=0 message=OK
  视频流: 1280x720
  url: https://upos-sz-estgcos.bilivideo.com/upgcxcode/85/19/42027451985/...
```

下载验证：
```
curl -H 'Referer: https://www.bilibili.com/' <直链>
→ http=200 size=14403232
→ /userdisk/My/bili_test.mp4  (14.4 MB，h264 1280x720)
```

**取流链路 100% 可用。**

## 三、踩到的一个技术坑（已解决）

`adb shell` 的输出有长度限制。`view` 接口返回 **1,010,517 字节**，
直接 `curl | cat` 会被截断，导致 `JSONDecodeError: Unterminated string`。

**解法**：`curl -o /tmp/xxx.txt` 落盘 → `adb pull` → 读本地文件。
`bili_fetch.py` 已按此实现（`http_get(..., tag='xxx')`）。

## 四、未打通的部分：无法带参调起 loli 的播放页

### 试过的写法

| 命令 | 结果 |
|---|---|
| `miniapp_cli start 8001687764241341 --tools_video '/userdisk/My/bili_test.mp4'` | ❌ 被当成模块名 `--tools_video.js` |
| `miniapp_cli start 8001687764241341 --tools_video` | ❌ 同样被当模块名，报 `could not load module filename '--tools_video.js'` |

日志证据：
```
fpath(.../a//--tools_video.js.bin) stat failed
ReferenceError: could not load module filename '--tools_video.js'
```

**`--{page}` 里传的字符串被当成模块文件路径**，页面名解析规则和我的假设不同。
`miniapp_cli start {appId} --{page}` 的 `{page}` 可能要求是**路由路径**（如 `pages/tools/video`），
而不是页面别名。

### 副作用（已恢复）

这次错误调起让 loli 的 VideoBridge 留下未清理的 framebuffer，
屏幕变成雪花（截图 329026 字节）。**启动另一个应用（PenBili）强制重绘后恢复正常**
（截图 47681 字节，推荐列表完整）。

> 经验：**loli 播放异常会导致 framebuffer 残留**，恢复办法是启动任意其他应用触发整屏重绘。

## 五、剩下的路

### 路 A：搞对 tools_video 的调起参数

继续试 `--pages/tools/video`、`--pages/tools/video.vue` 等写法。

### 路 B（更可靠）：写 loli 的播放队列，让它自己拉起

`/userdisk/loli/datas/desktop_play_queue.db` 是 JSON 数组，格式已实录：

```json
[{"platform":"qqmusic","title":"...","local_path":"...","is_local":true,
  "sourceType":"qqmusic", "play_url":"", ...}]
```

它支持 `local_path`（本地文件）和 `play_url`（直链）两种。
把 B 站直链写进队列，再让 loli 从桌面点播 —— 这条路**不需要任何调起参数**。

### 路 C：走 loli 的 `bili_local_videos.db`

`/userdisk/loli/datas/bili_local_videos.db` 有 70KB，是 loli 的「B 站本地视频」库。
往这里注册条目，可能在 loli 的播放列表里直接出现。

## 六、产物

| 路径 | 说明 |
|---|---|
| `projects/penbili-port/tools/bili_fetch.py` | **wbi 签名 + 取直链 + 下载**（完整可用） |
| `/userdisk/My/bili_test.mp4` | 实测下载的 14.4MB 横屏样片 |
| `C:\...\TEMP\bili_url.txt` | 最后一次取到的直链（会过期，需重新取） |

## 七、下一步建议

**优先试路 B**：写 `desktop_play_queue.db`，完全绕开调起参数问题。
一条 B 站直链 + 一次应用重启，就能验证 loli 是否能播横屏，
这正是「竖屏能播/横屏不能播」的对照实验。
