# 自动同步工具链（可用）

> 更新：2026-11-13　设备：S6P / appid 8001687764241341(loli)

在没有 loli 账号的前提下，**自动发现 B 站视频 → 取直链 → 下载 → 注册进 loli 视频库**。
跑完后重启 loli，视频就出现在它的「B 站本地视频」里，点开即播（横屏正常）。

---

## 一、三个工具

| 工具 | 用途 |
|---|---|
| `tools/bili_fetch.py` | 底层：wbi 签名、取 playurl、挑流 |
| `tools/bili_sync.py` | 单次同步：发现 → 过滤 → 下载 → 注册 |
| `tools/bili_watch.py` | 批量：多来源轮转，直到达到目标条数 |

---

## 二、常用命令

### 2.1 看一眼会做什么（不下载、不写库）

```bash
python tools/bili_sync.py -s popular --limit 5 --landscape --plan
```

输出示例：

```
=== 0. 环境检查 ===
  /userdisk 剩余: 7503 MB
  库内现有: 78 条
=== 2. 过滤 ===
  OK BV1V9W96uEVa   ok     1920x1080 128s  竹子从来都不欺人，只要你顺着它的脾气...
  OK BV1f4WR61EnR   ok     3840x2160 304s  无烟酒吧倒闭、张美玉抑郁...
```

### 2.2 同步一批

```bash
# 热门里取 10 条横屏、时长 1-10 分钟
python tools/bili_sync.py -s popular --limit 10 --landscape --min-dur 60 --max-dur 600

# 排行榜
python tools/bili_sync.py -s ranking --limit 10 --landscape

# 以库内视频为种子，扩散相关推荐（每个种子取 3 条）
python tools/bili_sync.py -s related --limit 15 --related-per 3 --landscape

# 手动指定（文件里一行一个 BVID，支持带其它文字）
python tools/bili_sync.py -s manual -f bvids.txt
```

### 2.3 长时间批量

```bash
# 目标新增 30 条，popular/ranking/related 轮转
python tools/bili_watch.py --target 30 --landscape --min-dur 60 --max-dur 900

# 每轮间隔 60 秒（适合挂后台慢慢跑）
python tools/bili_watch.py --target 50 --interval 60
```

达到目标或空间不足会自动停，最后重启 loli 让新内容生效。

### 2.4 库管理

```bash
python tools/bili_lib.py list           # 列表 + 文件大小 + 合计占用
python tools/bili_lib.py check          # 检查文件缺失
python tools/bili_lib.py clean --dry    # 预演清理（一定先跑这个）
python tools/bili_lib.py clean          # 执行清理
python tools/bili_lib.py remove <bvid>  # 删除单条
```

---

## 三、视频来源（未登录可用性实测）

| 接口 | 状态 | 说明 |
|---|---|---|
| `popular`（热门） | ✅ `code:0` | 分页可取，每页 20 |
| `ranking`（排行榜） | ✅ `code:0` | `rid=0&type=all` |
| `related`（相关推荐） | ✅ `code:0`，40 条/次 | **按视频扩散，适合沿主题采集** |
| `space/arc`（UP 主投稿） | ❌ `code:-352` 风控 | 未登录不可用 |

---

## 四、过滤参数

| 参数 | 说明 |
|---|---|
| `--landscape` | 只要横屏（`width >= height`） |
| `--portrait` | 只要竖屏 |
| `--min-dur` / `--max-dur` | 时长范围（秒） |
| `--limit` | 本次新增上限 |
| `--min-free-mb` | 剩余空间低于此值则停止（默认 800，watch 默认 1200） |
| `--plan` | 只列计划 |
| `--dry` | 下载但不写库（实测用） |
| `--no-restart` | 不重启 loli |

判据来自 `pagelist` 的 `dimension{width,height,rotate}`，**不额外消耗带宽**。

---

## 五、实测记录（2026-11-13）

| 操作 | 结果 |
|---|---|
| `--plan` popular 5 条 | ✅ 正确识别分辨率/时长/横竖屏 |
| 真实下载 1 条 | ✅ 29.8 MB mp4（1280×720 + aac）+ 1MB 封面 |
| `related` 扩散 | ✅ 4 条候选，正确拦掉 1 条竖屏（1080×1920） |
| `bili_watch` 目标 2 条 | ✅ 库 79 → **81 条**，自动重启 |
| 库校验 | ✅ 4 个测试条目全部在库，JSON 合法 |
| loli 运行 | ✅ 正常 |

---

## 六、实现要点（复用时的注意事项）

### 6.1 视频与音频是合流 mp4

`qn=80&fnval=4048&platform=html5` 返回的是**音画合一 mp4**，
不需要额外合并 DASH 的音轨。实测 `ffprobe` 显示 `h264 1280x720 + aac`。

### 6.2 每 3 条写一次库

长批量时中途失败不会丢全部进度（`bili_sync.py` 里的 `added % 3`）。

### 6.3 失败记录会被跳过

`sync_state.json` 记录 `done` / `failed`，下次同步自动跳过失败项，避免反复重试同一条。

### 6.4 封面可能很大

实测有 1MB 的封面（`.jpg`）。如果空间紧张，可以在 `register()` 里跳过封面下载
（`coverFile` 留空即可，不影响播放）。

---

## 七、已知限制

1. **画质上限 720p**：未登录只能拿 1280×720，即使源是 4K。
2. **无法带参调起播放页**：`miniapp_cli start ... --tools_video` 会被当成模块名，
   所以同步完只能重启 loli，由用户进「B 站本地视频」点播。
3. **UP 主投稿不可用**：`space/arc` 触发风控（`-352`），只能靠 popular/ranking/related 发现。
4. **直链会过期**：取到的 URL 有时效，工具是「取到就下载」，不做缓存复用。
