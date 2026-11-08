# 方向 3 · 路 B 执行结果：数据侧全通，待 UI 触发

> 时间：2026-11-08　前提：无 loli 账号

## 一、本轮完成的部分（全部实测）

| 环节 | 结果 |
|---|---|
| wbi 签名取直链 | ✅ `code:0` |
| 下载音画合一 mp4 | ✅ **24,846,153 字节**，`h264 1280x720 + aac` |
| 视频规格 | `dimension: 1920x1080, rotate: 0`（横屏） |
| 注册进 loli 视频库 | ✅ 94 → **95 条**，写回设备成功 |
| 文件落位 | ✅ `/userdisk/Favorite/bili/BV1ZCeb6NEyM/*.mp4` |
| 中文标题 | ✅ 正常写入，无乱码 |

### 关键技术修正

**问题**：`view` 接口返回约 **1MB**，其中含未转义字符，`json.loads` 一直报
`Unterminated string`（在 821310 位置）。

**修正**：改用 **`pagelist`** 接口 —— 只有 **408 字节**，且正好包含需要的全部字段：

```json
{"code":0,"data":[{"cid":42027451985,"page":1,"duration":206,
  "dimension":{"width":1920,"height":1080,"rotate":0}, ...}]}
```

**顺带收获**：`dimension.rotate` 是判断横竖屏的直接字段（0 = 横屏）。

（另确认：`adb pull` 本身不会被截断——设备 950775 字节，本地也是 950775 字节。）

## 二、loli 的视频库契约（已摸清）

`/userdisk/loli/datas/bili_local_videos.db` 是 JSON 数组，条目结构：

```json
{
  "author": "", "author_mid": 0,
  "bvid": "BV1ZCeb6NEyM",
  "complete": true,
  "cover": "https://i2.hdslb.com/...",
  "coverFile": "/userdisk/Favorite/bili/<bvid>/<name>.jpg",
  "danmaku": 0,
  "dir": "/userdisk/Favorite/bili/<bvid>",
  "name": "<标题>", "play": 0,
  "time": 1794149127045,
  "title": "<标题>",
  "videoFile": "/userdisk/Favorite/bili/<bvid>/<标题>.mp4"
}
```

消费方是 `playlist-6777586f.js` 里的 `getBiliLocalVideos()` →
`addBiliVideosToPlaylist()`，转换时用的类型标记是 **`bili_video`**、
`platform: 'bilibili'`、`file_ext: 'mp4'`、`is_local: true`。

`desktop_play_queue.db` 是**音乐队列**（qqmusic/song_mid/singer_text），
**不含视频字段**，所以不能用来喂视频。

## 三、没做完的一步：需要 UI 触发

数据都就位了，但 `getBiliLocalVideos` 只在用户**进入「播放列表/我的」**时才执行。
没有 API 能直接命令 loli"播放这个文件"。

### 尝试过且失败的方式

| 方式 | 结果 |
|---|---|
| `miniapp_cli start ... --tools_video` | ❌ 被当模块名，报 `could not load module filename '--tools_video.js'` |
| `miniapp_cli start ... --tools/video` | ❌ 同上 |
| 写 `desktop_play_queue.db` | ❌ 那是音乐队列，无视频字段 |

## 四、需要你做的（很简单，1 分钟）

设备就在你手边，请这样操作：

1. 打开 **loli**（计算器图标）
2. 进 **「我的」** 或 **「桌面 → 音乐/播放列表」**
3. 找 **「B 站本地视频」** 或 **「播放列表」** 入口
4. 应该能看到一条：
   **`"乡土凝存温情，善念永续流年."【Blue Dragon-Inst】【乡土の小曲】`**
5. 点它播放

**如果它能播出来** → 说明 loli 播放器吃这条横屏视频没问题，
「PenBili 横屏起播失败」的根因就彻底坐实是**它的 JS 尺寸计算缺陷**，
而且证明了「外部取流 + loli 播放」这条路可行。

**如果播不出来** → 说明 loli 也处理不了这个 1280x720（需要特定的尺寸约束），
那我们就知道 `VideoBridge` 其实有尺寸限制，需要看它的 `dimension` 要求。

两种情况都是有效结论。

## 五、产物

| 路径 | 说明 |
|---|---|
| `tools/bili_fetch.py` | wbi 签名 + 取直链（已改用 pagelist） |
| `tools/bili_register.py` | 取流 + 下载 + 注册进 loli 库（可复用处理任意 bvid） |
| 设备 `/userdisk/Favorite/bili/BV1ZCeb6NEyM/` | 已落位的 24.8MB 横屏样片 |
| 备份 | `bili_local_videos.db.bak`、`desktop_play_queue.db.bak` |

用法（对任意视频）：

```bash
python projects/penbili-port/tools/bili_register.py BV1xxxxxxxxx
```
