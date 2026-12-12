# mock_store — pstore 商店本地离线模拟

无需外网、无需真机，在本地把 `pstore`（`releases/cvi/pstore-glibc-S.amr`）的
「拉取软件库 → 查详情 → 试用/下单 → 取下载地址 → 下载 → 校验 → 上报」整条链路跑通。

## 协议来源

不是猜的，是从 amr 字节码里挖出来的（`store-9a215eab.js.bin` 的 URL 常量 +
`local_io-859d8235.js.bin` 的签名头），详见
[`docs/reports/pstore_1.1.40_analysis.html`](../../docs/reports/pstore_1.1.40_analysis.html)。

## 文件

| 文件 | 作用 |
| --- | --- |
| `mock_server.py` | 单文件 `http.server` 服务端，实现 22 条 `/api/device/*` 路由 + 静态下载 |
| `client_sim.py` | 模拟客户端，按真实调用顺序跑完整流程并做 size/sha256 校验 |
| `build_catalog.py` | **从仓库里现成的 `.amr` 扫出真实应用**，生成 `data/catalog.json` 并拷包到 `files/` |
| `download_all.py` | 批量下载商店**全部应用**到 `pstoredownload/`，带断点续传与 sha256 校验 |
| `data/catalog.json` | 软件库数据、公告、协议、赞助档位、CDN 列表（由 `build_catalog.py` 生成） |
| `files/` | 被下载的真实 amr（`build_catalog.py` 从全仓收集，文件名 `<appid>__<应用名>.amr`） |
| `state.json` | 运行时生成的设备/订单状态（可随时删掉重来） |

当前库内容：**46 个应用 / 133.9 MB**（工具 22、教育 10、娱乐 10、系统服务 4），
**不含商店本体**（appid `8001782559140681`，其 appName 其实是「学习计划」，必须按 appid 排除）。

## 用法

```powershell
# 1) 起服务
python tools\mock_store\mock_server.py --port 8899

# 2) 另开一个窗口，跑客户端
python tools\mock_store\client_sim.py --out work\mock_dl
python tools\mock_store\client_sim.py --appid 8001654057944134   # 走试用+下单分支（背单词，付费）

# 3) 把库里全部应用下下来（46 个 / 133.9 MB）
python tools\mock_store\download_all.py --out pstoredownload
```

**重建目录**（从仓库里新增/更新了 amr 之后）：

```powershell
python tools\mock_store\build_catalog.py --dry-run   # 只打印将要收录的清单
python tools\mock_store\build_catalog.py             # 写 catalog.json 并拷贝包到 files/
```

严格模式（要求 5 个签名头齐全，但不校验签名值）：

```powershell
python tools\mock_store\mock_server.py --port 8899 --strict-sign
```

## 路由表

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/device/activate` | 设备激活，返回 `device_key` |
| POST | `/api/device/rotate-key` | 轮换密钥 |
| POST | `/api/device/license` | 查授权/试用 |
| GET/POST | `/api/device/software` | 软件库分页（`keyword`/`category`/`page`/`page_size`） |
| GET | `/api/device/software/search` | 搜索（`q=`） |
| GET | `/api/device/software/detail` | 详情（`appid=`） |
| GET | `/api/device/software/download` | 取下载地址 |
| POST | `/api/device/order/create` | 下单 |
| GET | `/api/device/order/status` | 查订单（mock：查即视为已付并授权） |
| POST | `/api/device/trial` | 开始试用 |
| POST | `/api/device/report` | 上报 |
| GET | `/api/device/announcements` | 公告 |
| GET | `/api/device/agreements` | 协议列表 |
| POST | `/api/device/agreements/accept` | 同意协议 |
| GET/POST | `/api/device/update` | 检查自更新 |
| GET | `/api/device/sponsors` | 赞助列表 |
| POST | `/api/device/sponsors/clear` | 清除赞助 |
| GET | `/api/device/sponsor/tiers` | 赞助档位 |
| POST | `/api/device/sponsor/order` | 赞助下单 |
| GET | `/api/pstore/cdn-probe` | CDN 探测 |
| GET/POST | `/api/device/app-lock` | 应用锁状态 |
| POST | `/api/device/app-lock/ack` | 应用锁确认 |
| GET | `/files/<name>` | 静态下载（支持 `Range`，返回 206） |

## 与真机的差别（有意为之）

- **不校验 `X-Signature`**：待签串的精确拼法（`splitUrl`/`escapedPath`/`path`/`query`
  那几个 helper 的组合顺序）尚未从字节码完全还原。默认只把 `X-Device-Id` 当身份。
  `--strict-sign` 仅检查 5 个头是否都发了。
- **下单即支付**：`order/status` 被查一次就把订单置为 `paid` 并写入 `authorized`。
- **自更新恒为有新版本**：固定 `1.1.41`，用来验证更新分支。
- **CDN 只有本地源可用**：`cdn_origins[0]` 指向 `127.0.0.1`，`cdn-probe` 只给它打 `ok`。

## 已验证

- **全量下载 46/46 成功**：`download_all.py` 拉完 46 个真实应用共 133.9 MB，
  每个包 size/sha256 双校验通过，zip 完整性 46/46，包内 `manifest.json` 的
  `appid/appName/version` 与 `catalog.json` 逐条一致。
- 免费应用：activate → license → list → search → detail → download → fetch → report，
  size 2034465 / sha256 双校验通过，实测 ~240 MB/s（本机回环）。
- 付费应用：额外走 trial(7 天) → order/create(12800) → order/status(paid) → 下载授权，
  size 1487439 校验通过。
- `--strict-sign` 缺头返回 `code=401`，补齐 5 头后正常。
- `Range: bytes=0-99` 返回 `206` + `Content-Range`。
- 错误分支：未知 appid → `code=404`；不存在的路由 → HTTP 404；免费应用申请试用 → `code=403`。

## 踩过的坑

- **中文文件名下载 404**：客户端把 CDN 路径里的文件名做了 percent-encoding，
  服务端 `/files/` 分支必须先 `urllib.parse.unquote()` 再 `basename()`。
- **列表接口很慢**：`file_meta()` 每次都重算 134 MB 的 sha256，已加
  `_sha256_cached()` 按 `(path, mtime_ns, size)` 缓存。
- **下载文件名带双重前缀**：CDN 给的文件名本身已是 `<appid>__<名称>`，
  客户端拼路径时会再剥一次前缀，避免 `8001650599023931__8001650599023931__播放器.amr`。
