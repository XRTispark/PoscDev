# 工具与结论汇总（最终版）

> 更新：2026-11-11　设备：S6P（CVI cv182x / Buildroot / armv7l）

---

## 一、核心结论

**「PenBili 横屏起播失败」的根因已彻底坐实，且已有一条完全可用的替代方案。**

| 结论 | 证据 |
|---|---|
| loli 能播横屏视频 | `video_pipeline.db` 实录 `state:"playing"`、`rotation:270`、`logical 470×160 → native 160×470` |
| PenBili 不能播横屏 | 用户实测；且它靠 JS 算 `transpose`+`scale`，横屏尺寸链算错 |
| PenBili 拿不到 loli 的 Video 模块 | `$falcon.__JSAPI` 只有 http/storage，`_modules`/`_serviceMap` 全空 |
| 外部取流 + loli 播放完全可行 | 已端到端跑通并用横屏视频验证（见下） |

---

## 二、可用的工具链

### 2.1 `tools/bili_fetch.py` —— 取流

自行实现 B 站 **wbi 签名**，未登录也能拿到播放直链。

```bash
python tools/bili_fetch.py BV1ZCeb6NEyM
```

关键实现：

- wbi 密钥来自 `nav` 接口（返回 `-101` 未登录，但 `wbi_img` 照发）
- 混淆表 `MIXIN_KEY_ENC_TAB`（64 项）+ `mixin_key = (img_key+sub_key)[TAB][:32]`
- `w_rid = md5(sorted_query + mixin_key)`
- **用 `pagelist`（408 字节）替代 `view`（1MB）**取 cid / dimension
  —— `view` 响应含未转义字符，`json.loads` 会报 `Unterminated string`

### 2.2 `tools/bili_register.py` —— 下载并注册进 loli

```bash
python tools/bili_register.py BV1ZCeb6NEyM
```

流程：取流 → 下载音画合一 mp4 → 写入 `bili_local_videos.db` → 重启 loli

### 2.3 `tools/bili_lib.py` —— 库管理

```bash
python tools/bili_lib.py list           # 列出条目 + 文件大小 + 合计占用
python tools/bili_lib.py check          # 检查文件缺失
python tools/bili_lib.py clean --dry    # 预演清理
python tools/bili_lib.py clean          # 执行清理
python tools/bili_lib.py remove <bvid>  # 删除单条
python tools/bili_lib.py add <bvid>...  # 批量取流注册
```

---

## 三、踩过的坑（都会再遇到）

### 3.1 adb shell 回传中文文件名会变 `?`

`adb shell "wc -c < '中文名.mp4'"` 命令本身正常，但**回传的 stdout 里中文变成 `?`**。
→ 不能用文件名做 key，必须用**索引对齐**。

### 3.2 `printf` 批量输出会被换行切碎

`printf "%s " $(...)` 的多条输出会被 adb 拆成不同行，按 token 对齐必然错位。
→ 改为**推一个 .sh 脚本到设备**，输出「索引 大小」两列。

### 3.3 `complete=false` 不等于文件缺失

库里 **49 条 `complete=false` 但文件确实存在、能播**。
早期 `clean` 逻辑把 `complete=false` 当失效，差点误删 56 条。
→ 判定必须是**文件实际不存在**才删；`--dry` 救了一次。

### 3.4 loli 播放异常会留下雪花屏

错误调起 `tools_video` 后 framebuffer 残留噪点（截图 329026 字节）。
→ 启动任意其他应用（如 PenBili）触发整屏重绘即可恢复（47681 字节）。

### 3.5 `miniapp_cli start --xxx` 不能带参进子页面

`--tools_video`、`--tools/video` 都被当成模块文件名，
报 `could not load module filename '--tools_video.js'`。
→ 目前只能靠 UI 操作触发播放。

---

## 四、loli 视频库契约

`/userdisk/loli/datas/bili_local_videos.db`（JSON 数组）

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

消费方：`playlist-6777586f.js` 的 `getBiliLocalVideos()` → `addBiliVideosToPlaylist()`，
类型标记 `bili_video`、`platform:'bilibili'`、`file_ext:'mp4'`、`is_local:true`。

`desktop_play_queue.db` 是**音乐队列**（qqmusic/song_mid），**不含视频字段**，不能喂视频。

---

## 五、当前设备状态

| 项 | 值 |
|---|---|
| 视频库条目 | **78 条**（清理掉 7 条文件缺失的） |
| 库占用 | 约 2.7 GB |
| 我添加的样片 | `BV1ZCeb6NEyM` 横屏 1280×720，24.8MB，**可正常播放** |
| 备份 | `bili_local_videos.db.bak`、`.bak2`、`.before_clean`、`desktop_play_queue.db.bak` |
| loli 运行 | 正常（计算器主页） |

---

## 六、如果还想让 PenBili 自己也能播横屏

那需要**修 PenBili 的 JS 尺寸/旋转计算**（不换播放器）：

| 符号（在 `player-13790b74.js.bin`） | 需修正方向 |
|---|---|
| `fitLogicalRect` | 横屏时交换宽高 |
| `logicalRectToPhysicalRect` | 带 rotation 参与换算 |
| `probeVideoRects` / `playVideoRects` | 同上 |
| `dimsForQn` | 检查是否返回 landscape 维度 |

参照物就是 loli 的实录：**`logical [5,45,470,160]` → `native [5,45,160,470]`，`rotation: 270`**。

这需要反编译 PenBili 字节码并重编译——设备端编译器 `qjsc_cvi` 已就绪，但工作量远大于现有方案。
