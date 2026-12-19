---
name: pstore-dev
description: 逆向有道词典笔 PStore 应用商店设备端接口并用 tools/pstore_client 拉取、校验官方 .amr 包的开发与排障手册。
---

# PStore 设备端接口与 pstore_client

面向有道词典笔 **PStore（store.posc.net）** 的研究：模拟笔端注册设备、过协议、取授权列表、下载官方 `.amr`，并用 `amr_lint.py` 校验产物。仅用于个人研究（见文末免责声明）。

依据：`docs/PStore设备端接口逆向.md`、`docs/接力开发交接文档.md`、`tools/pstore_client/`（`pstore_client.py`、`fetch_x7p.py`）、`tools/rebuild/amr_lint.py`、`pstoredownload/`、`pstoredownloadrk/`、`work/pstore_ext_x7p/`。

## 关键事实速查

| 项 | 值 |
|---|---|
| Base URL | `https://store.posc.net`（可用环境变量 `PSTORE_BASE` 覆盖；别改成 http） |
| 客户端 User-Agent | `PStore/1.2.4` |
| 笔端实现 | QuickJS 小程序，逻辑在 `store-*.js.bin` / `download_flow-*.js.bin` / `local_io-*.js.bin` |
| 时间戳单位 | **秒**（毫秒 → `DEVICE_AUTH_EXPIRED`） |
| A7 SKU | `OVERHEAD_Y09_SKU_CHN_PRO` → 机型名 `A7` |
| X7P SKU | `OVERHEAD_Y02_SKU_CHN_PLUS` → 机型名 `X7P` |
| A7 凭据 | `tools/pstore_client/device.json` |
| X7P 凭据 | `tools/pstore_client/device_x7p.json`（不进版本库） |
| A7 产物 | `pstoredownload/`（99 个包 / 256.9 MB，官方 sha256 全过） |
| X7P 产物 | `pstoredownloadrk/`（156 个包 / 884.8 MB，官方 sha256 全过） |
| 校验工具 | `tools/rebuild/amr_lint.py` |

## 接口表（设备端）

| 方法 | 路径 | 关键参数（真实名） | 说明 / 响应 |
|---|---|---|---|
| POST | `/api/device/activate` | body `{device_id, sku, storageFingerprint}` | **免签名**；201 → `{device_id, secret_key, key_version}` |
| GET | `/api/device/agreements` | — | `{pending:[...], items:[{type,version}]}` |
| GET | `/api/pstore/agreements/{type}` | — | 协议正文 |
| POST | `/api/device/agreements/accept` | body `{"items":[{"type":"user_terms","version":"1.1"}, ...]}` | 不同意则后续一律 `403 consent_required` |
| GET | `/api/device/software` | `sku`（可加 `page`、`perPage`、`sort`、`order`、`category`） | 授权列表，见下方响应结构 |
| GET | `/api/device/software/search` | `sku` + `q` | 结构同列表（software[]）；缺参 → 400 `MISSING_PARAM` |
| GET | `/api/device/software/detail` | `sku` + `appid` | 单对象，比列表多 `history_allowed`、`models`、`screenshots` |
| GET | `/api/device/download/<token>` | `download_url` 原值 | 真实包 `application/zip`（`.amr` 即 zip） |
| GET | `/api/public/store` | — | 公开，`models[].sku_pattern`（30 个机型 SKU） |
| GET | `/api/public/store/download` | — | 公开免签，取 store 自身包（appid `8001782559140681`，不在 A7 授权列表） |

签名请求统一头：`User-Agent`、`X-Device-Id`、`X-Timestamp`、`X-Nonce`、`X-Signature`、`X-Device-Storage`、`Content-Type: application/json`。
`X-Device-Storage` 取 `device.storage_fingerprint`，可为空串。

## 签名算法（核心）

```
msg = METHOD \n path \n query \n timestamp \n nonce \n sha256hex(body)
X-Signature = HMAC-SHA256(secret_key, msg) 的 hex
```

- `timestamp` 为 **秒级** `int(time.time())`；`nonce` 为随机 hex（`uuid.uuid4().hex`）。
- `query` 是**不含 `?` 的原始查询串**（如 `sku=OVERHEAD_Y09_SKU_CHN_PRO`），`path` 不含 query。
- `body` 为空时 `sha256(b"")`；`GET` 的 `body` 恒为空。
- 实现在 `pstore_client.sign()`（39–41 行）与 `request()`（44–66 行）。

### 验证状态对应的错误码

| 现象 | 含义 |
|---|---|
| `DEVICE_AUTH_EXPIRED` | 时间戳用了毫秒（或偏差过大） |
| `DEVICE_SIGNATURE_INVALID` | 时间窗通过、但签名不对（msg 拼装/密钥/query 错） |
| `DEVICE_NOT_BOUND` | `X-Device-Id` 不是已注册设备 |
| `403 SKU_MISMATCH` | 请求的 `sku` 与注册时不一致 → 换机型需重新 activate |
| `403 consent_required` | 还没调 `agreements/accept` |

## 设备身份与 SKU

- `device_id` = `sha256(os.urandom(32)).hexdigest()`（64 位 hex）；服务端不校验格式，只要未被占用。`activate()` 会把 `device_id/secret_key/sku/key_version/storage_fingerprint/activated_at` 写回 `device.json`。
- `device.json`：A7，`sku=OVERHEAD_Y09_SKU_CHN_PRO`，2026-12-12 11:49:14 激活。
- `device_x7p.json`：X7P，`sku=OVERHEAD_Y02_SKU_CHN_PLUS`，2026-12-16 22:35:59 激活；`fetch_x7p.py` **直接读这个文件**（不走 activate），因此 X7P 拉取不会改动 A7 凭据。
- 一个 `device_id` 绑一个 SKU。`fetch_x7p.py` 已入库；`device_x7p.json` 已列入 `.gitignore`（含 `secret_key` 明文，**不要提交**），换机器后按需 `--activate --sku OVERHEAD_Y02_SKU_CHN_PLUS` 重新生成。
- 未知 SKU/换机型：查 `/api/public/store` 的 `models[].sku_pattern`，再 `--activate --sku <新SKU>`。

## 工具用法（--help 实测）

### `tools/pstore_client/pstore_client.py`

```
usage: pstore_client.py [-h] [--activate] [--sku SKU] [--list]
                        [--download-all] [--download APPID] [--out OUT] [--json]
```

| 参数 | 作用 |
|---|---|
| `--activate` | 注册新设备（写 `device.json`）；`--sku` 默认 `OVERHEAD_Y09_SKU_CHN_PRO` |
| `--list` | 列出可见应用（`--json` 只作用于列表） |
| `--download-all` | 下载全部（断点续跑：已存在且大小可对上就跳过） |
| `--download APPID` | 只下某个 appid |
| `--out OUT` | 输出目录，默认 `pstoredownload` |

示例：

```bash
py -3 tools/pstore_client/pstore_client.py --activate --sku OVERHEAD_Y09_SKU_CHN_PRO
py -3 tools/pstore_client/pstore_client.py --list
py -3 tools/pstore_client/pstore_client.py --list --json
py -3 tools/pstore_client/pstore_client.py --download-all --out pstoredownload
py -3 tools/pstore_client/pstore_client.py --download 8002048151526020
```

每次运行流程：`activate`（或读 `device.json`）→ `ensure_consent` → `fetch_catalog`（全量）→ 按参数列表/下载。
**`pstore_client.py` 没有 `--search`/`--detail` 子命令**；要按关键词查或取详情，直接调 Python API（见下）。
下载写 `manifest.json` 到 out 目录；`failed` 非空则退出码 1。

### `tools/pstore_client/fetch_x7p.py`

```
usage: fetch_x7p.py [-h] [--out OUT] [--list-only] [--json]
```

```bash
py -3 tools/pstore_client/fetch_x7p.py --out pstoredownloadrk
py -3 tools/pstore_client/fetch_x7p.py --list-only --json
```

`--list-only` 时 `download_url` 为空的行会标 `(unauthorized)`。流程与 A7 相同，仅设备凭据换成 `device_x7p.json`。

### 直接调接口（搜索/详情/分页）

```python
import sys, json, urllib.parse
sys.path.insert(0, "tools/pstore_client")
import pstore_client as P
d = P.load_state()                      # 或 json.load(open("tools/pstore_client/device_x7p.json"))
q = urllib.parse.urlencode({"sku": d["sku"], "q": "2048"})
st, raw, hd = P.request(d, "GET", "/api/device/software/search", q)
print(st, raw[:300])
# detail: {"sku": d["sku"], "appid": "8002048151526020"}
# 分页: {"sku": ..., "page": "2", "perPage": "5", "sort": "downloads", "order": "desc"}
```

## 响应结构

`/api/device/software` 顶层：`categories`、`cdn_origins`、`device`（`{name, sku}`）、`hot_sort`、`order`、`page`、`perPage`、`software`、`sort`、`totalItems`。
2026-12-18 实测 A7：`perPage=114`、`totalItems=114`、`sort="name"`、`order="asc"`、`hot_sort=true`；`categories` 为 `工具/娱乐/游戏/教育/生活/系统增强`；`cdn_origins` 为 `["https://store.posc.net","https://edgeone.store.posc.net","https://pstore.posc.net"]`。

`software[]` 关键字段：`appid`、`app_name`、`latest_version`、`category`、`size`、`checksum`（sha256）、`download_url`、`icon_url`、`authorized`、`billing_type`、`is_paid`、`pkg_format`、`developer`、`developer_id`、`rating`、`downloads`、`is_beta`、`off_sale`、`update_description`、`min_required_version`、`force_update`、`force_auto_update`、`accept_feedback`、`has_iap`、`can_trial`、`trial_days`、`trial_active`、`trial_claimed`、`period_days`、`lifetime_price`、`price`、`entitlement_expires_at`、`gift_code`、`free_download`、`unmaintained`、`is_new`、`listed_at`、`software_description`。

示例（`2048`）：`appid 8002048151526020`、`latest_version 2.0.1`、`size 36381`、`checksum 4db7261a…a47020`、`download_url "/api/device/download/cs4xlgdiej172qf"`。

`detail` 额外字段：`history_allowed`、`models`、`screenshots`。

## 产物目录与校验

- `pstoredownload/`（A7，102 个可见/99 ok/3 failed）、`pstoredownloadrk/`（X7P，165 可见/156 ok/9 failed）。
- 文件名 = `appid_app名_版本.pkg_format`（`_file_name()` 会剔除 `\/:*?"<>|`），默认 `.amr`。
- `manifest.json` 结构：`generated_at`、`base`、`device{device_id,sku,model}`、`count`、`ok[]`、`failed[]`；`ok[]` 含 `appid/app_name/version/category/pkg_format/file/size/sha256/checksum_match/size_match/ok/ms`，命中已有文件时多 `cached: true`、`ms: 0`。
- 客户端只存 `checksum_match`/`size_match` 布尔值，**不自动删除校验不符的文件**，自己看字段。注意退出码只取决于 `failed`，`MISMATCH` 的文件也会保留并返回 0，别把它当通过。

校验命令（`tools/rebuild/amr_lint.py`，无 `--help`，直接跑即校验）：

```bash
py -3 tools/rebuild/amr_lint.py pstoredownload          # 逐个校验
py -3 tools/rebuild/amr_lint.py pstoredownload pstoredownloadrk
py -3 tools/rebuild/amr_lint.py --stats pstoredownload   # 只统计分布
```

规则：zip 合法；`manifest.json` 顶层必填 `appName/version/appid/cert`；`cert` 覆盖除 `manifest.json` 外全部文件（`{相对路径:{size,md5}}`）；`.js.bin` 首字节必须 `0x01`；zip 内路径用 `/`。`!` 是 warning（如 `未受签文件: app_icon.png`），不算失败。输出末尾 `N/N 通过`，全过退出 0。

## 坑（都踩过）

- **时间戳单位**：毫秒 → 所有请求都像“过期”，必须秒级。
- **签名的 query**：要和实际 URL 上的 query 一字不差（含编码），空串就是空串。
- **`download_url` 是唯一判据**：为空时请求该路径会回落到 761 字节的站点 SPA 页面且 HTTP 200，只看状态码会把 HTML 当安装包存下来。先 `if not app.get("download_url")` 跳过。
- **协议**：没 `accept` 协议 → 一律 `403 consent_required`；`ensure_consent()` 已自动处理。
- **HTTP vs HTTPS**：`BASE` 是 HTTPS；别改成 http，也别用会被 CDN 重定向的 http 地址。
- **User-Agent**：签名请求用 `PStore/1.2.4`；`activate()` 另发 `Accept: application/json`。
- **网络超时**：`request()` 默认 `timeout=180`；失败返回 `(-1, str(e), {})`，下载循环重试 3 次（间隔 `1.5*(attempt+1)`）。
- **权限边界**：未购买/未授权应用（A7 3 个、X7P 9 个）`authorized:false` + `download_url:""`，客户端记 `unauthorized (download_url 为空，需先购买)` 并计入 `failed`。
- **`--json`**：只对 `--list`/`--list-only` 生效，不改变下载输出。
- **`tools/mock_store/` 是旧的本地 mock**，不是真实服务端，勿引用其结果。
- **SKU 与设备不匹配**：`403 SKU_MISMATCH`；换机型重新注册，别改 `device.json` 的 sku。
- **`work/pstore_ext_x7p/`** 是展开的 store 字节码（`store.js.bin` 775,949 B 等）与 `manifest.json`，可用来查接口名的真实来源（atom 表），别当接口文档抄。

## 免责声明

本项目代码与产物只用于**个人学习/互操作研究**。下载到的应用与字节码版权归原作者/厂商所有；**不要分发、再发布或商用**这些受版权保护的应用包，也不要用于绕过付费。研究结束请删除相关产物。
