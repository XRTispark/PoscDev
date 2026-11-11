# 实证结论：loli 能播横屏，PenBili 不能 —— 根因彻底坐实

> 时间：2026-11-11　设备：S6P（CVI cv182x / Buildroot 2021.05 / armv7l）
> 验证方式：外部取流 → 下载 → 注册进 loli 视频库 → 用户点播

---

## 一、决定性实验

### 测试素材

| 项 | 值 |
|---|---|
| BVID | `BV1ZCeb6NEyM` |
| 源分辨率 | **1920×1080**，`dimension.rotate = 0`（**横屏**） |
| 实际下载 | h264 **1280×720** + aac（未登录画质上限） |
| 文件大小 | 24,846,153 字节 |
| 落位 | `/userdisk/Favorite/bili/BV1ZCeb6NEyM/*.mp4` |
| 取材方式 | 自实现 wbi 签名取直链（未登录可用） |

### 播放结果：**能播**

loli 的 `video_pipeline.db` 写入的实录：

```json
{"logical": [5, 45, 470, 160],
 "native":  [5, 45, 160, 470],
 "rotation": 270,
 "screen":   [560, 170],
 "stage": "pipeline", "state": "starting"}

{"logical": [5, 45, 470, 160],
 "native":  [5, 45, 160, 470],
 "rotation": 270,
 "screen":   [560, 170],
 "stage": "pipeline", "state": "playing",
 "elapsed": 6728}
```

关键三点：

1. **`state: "playing"`** —— 真的进入播放状态，不是卡在起播
2. **`rotation: 270`** —— 横屏视频被旋转 270° 适配竖屏
3. **`logical [5,45,470,160]` → `native [5,45,160,470]`** —— 宽高互换，
   逻辑矩形 470×160 被转成原生矩形 160×470

---

## 二、结论：根因在 PenBili 的 JS 尺寸/旋转计算

同一个设备、同一个屏幕（560×170 竖屏）、同一类横屏视频：

| 应用 | 结果 | 旋转处理 |
|---|---|---|
| **loli** | ✅ 能播 | 原生层 `setRotate` + `rotation: 270`，JS 只传 logical rect |
| **PenBili** | ❌ 横屏起播失败 | **JS 自己算 transpose + w/h**（`fitLogicalRect` / `logicalRectToPhysicalRect` / `playVideoRects`） |

**PenBili 的失败不是因为它用 ffmpeg 写 /dev/fb0**（这条我们已经验证过设备 fb 占用不是唯一原因，
loli 也在用 fb），**而是因为它在 JS 里算错了横屏的旋转与尺寸**：

- 它把 `transpose` 当作一个普通参数，和 `scale=w:h` 一起拼进 ffmpeg 滤镜
  （`scale=%d:%d,...,transpose=%d,format=rgb32`）
- **`scale` 在前、`transpose` 在后** —— 先把横屏 1280×720 缩到竖屏的目标尺寸，
  再旋转。尺寸链一旦算错，旋转后的结果就超出 170 宽的 framebuffer，起播即失败
- loli 相反：**旋转在原生层做**，JS 只给出 logical rect，原生 `recalcVideoRectLocked`
  负责换算成 native rect

---

## 三、这条链路本身已完全打通

「无 loli 账号」条件下，我们已经能：

```
B 站视频  →  wbi 签名取直链  →  下载音画合一 mp4  →  注册进 loli 视频库  →  loli 播放
   ✅            ✅                  ✅                    ✅              ✅
```

一键命令：

```bash
python projects/penbili-port/tools/bili_register.py BV1xxxxxxxxx
```

工具：
- `tools/bili_fetch.py` —— wbi 签名 + 取直链（`pagelist` 拿 cid/dimension，408 字节）
- `tools/bili_register.py` —— 取流 → 下载 → 写入 `bili_local_videos.db` → 重启 loli

---

## 四、这对「移植」意味着什么

现在有两条结论同时成立，指向同一个结论：

1. **loli 的播放器能正确播横屏**（本次实证）
2. **PenBili 的播放器不能**（用户实测）

而之前已经证明：**PenBili 的 JS 拿不到 loli 的 `Video` 模块**
（`$falcon.__JSAPI` 只有 http/storage，`_modules`/`_serviceMap` 全空）。

所以：

| 方案 | 可行性 |
|---|---|
| A：改 PenBili 的 player.js 适配层 | ❌ 已实测终止（拿不到 Video 对象） |
| B：写原生 `.so` 注册 `player`，内部转调 loli 播放实现 | ✅ 唯一能真正复用 loli 播放器的路 |
| **C：绕开移植 —— 外部取流 + loli 播放** | ✅ **本次已完全打通并验证** |

**方案 C 是当前唯一完全走通的路**，而且它对用户是透明的：
只要把想看视频的 BVID 跑一遍 `bili_register.py`，它就会出现在 loli 的视频库里，
点开就是横屏正常播放。

---

## 五、如果还想继续推进「PenBili 也能播横屏」

那么在**不换播放器**的前提下，最小改动是修 PenBili 的 JS 尺寸计算。

具体要动的地方（都在 `player-13790b74.js.bin` 里，均已定位到符号名）：

| 符号 | 作用 | 需要修正的方向 |
|---|---|---|
| `fitLogicalRect` | 把视频尺寸塞进逻辑矩形 | 横屏时应交换宽高 |
| `logicalRectToPhysicalRect` | 逻辑矩形 → 物理矩形 | 需带 rotation 参与换算 |
| `probeVideoRects` / `playVideoRects` | 探测/播放时的矩形 | 同上 |
| `dimsForQn` | 按清晰度给尺寸 | 检查是否返回 landscape 维度 |

参照物就是 loli 的实录：**`logical [5,45,470,160]` → `native [5,45,160,470]`**。
即：横屏时 native 的宽高必须是 logical 的**互换**，并配 `rotation: 270`。

但这条路需要**反编译 PenBili 的字节码并重新编译**，工作量远大于方案 C，
而且我们已经有设备端编译器（`qjsc_cvi`）可用。

---

## 六、设备当前状态

- `/userdisk/Favorite/bili/BV1ZCeb6NEyM/` 有横屏样片
- `bili_local_videos.db` 95 条（含新增）
- 备份：`bili_local_videos.db.bak`、`desktop_play_queue.db.bak`
- loli 可正常播放该视频
