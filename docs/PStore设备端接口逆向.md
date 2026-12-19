# PStore 设备端接口逆向 —— 从签名破解到批量下载

> 2026-12-12
> 结论：**已完全打通笔端 PStore 的真实调用链**，可像笔一样注册设备、过协议、取授权列表、下载全部应用。
> 产物：`tools/pstore_client/`（客户端）、`pstoredownload/`（99 个真实安装包，256.9 MB）。

---

## 一、为什么之前的"下载"是假的

此前 `tools/mock_store/` 那套是**本地 mock**：自己造 manifest、自己造目录、自己发字节。
它证明不了任何事 —— 真正的服务端根本没见过你。

真正的入口在这里：`https://store.posc.net`，笔端 PStore 是 QuickJS 小程序，逻辑全在
`store-9a215eab.js.bin` / `download_flow-e1458d8b.js.bin` / `local_io-859d8235.js.bin` 三个包里。

---

## 二、签名算法（核心突破）

从 `local_io` 的 atom 表拿到符号名：

```
sha256Raw  sha256Hex  hmacSha256Hex  splitUrl  escapedPath  toHex  randomNonce
signRequestHeaders  X-Device-Id  X-Timestamp  X-Nonce  X-Signature  X-Device-Storage
```

穷举验证（`work/pstore_ext/brute_sign.py` 的思路）后确认为：

```
msg = METHOD \n path \n query \n timestamp \n nonce \n sha256hex(body)
X-Signature = HMAC-SHA256(secret_key, msg)   → hex
```

**两个致命细节：**

| 细节 | 错误做法 | 现象 |
|---|---|---|
| 时间戳单位 | 毫秒 | `DEVICE_AUTH_EXPIRED`（所有请求都像"过期"） |
| 时间戳单位 | **秒** | 正常进入验签，错误签名返回 `DEVICE_SIGNATURE_INVALID` |

正是把"毫秒"改成"秒"之后，服务端才肯真正验签 —— 这是整条路的分水岭。
在此之前所有失败都被误判成"时间窗口不对"，实际上压根没走到验签那一步。

> 另一个坑：`X-Device-Id` 必须是**真实注册过**的设备，否则返回 `DEVICE_NOT_BOUND`。
> 这三个错误码能精确区分"没注册 / 没验签 / 验签过但参数错"。

---

## 三、完整调用链（实测）

```
1. POST /api/device/activate
     body: {device_id, sku, storageFingerprint}
     → 201 {device_id, secret_key, key_version}

2. GET  /api/device/agreements          查协议状态
   GET  /api/pstore/agreements/{type}   取正文
   POST /api/device/agreements/accept   提交同意
     body: {"items":[{"type":"user_terms","version":"1.1"},
                     {"type":"privacy","version":"1.1"}]}
     ※ 不签协议，后面所有接口一律 403 consent_required

3. GET  /api/device/software?sku=XXX    取该机型授权列表
     → software[] 含 download_url / checksum / size / authorized

4. GET  /api/device/download/<token>    下真实安装包（application/zip）
```

`activate` 不需要签名（设备还没密钥），但 `device_id` 必须自己生成 —— 它是
sha256 长度的 hex 串，服务端不校验格式，只要没被占用。

---

## 四、SKU 与机型

`/api/public/store` 的 `models[]` 给出 `sku_pattern`，共 30 个。实测注册 A7：

```
OVERHEAD_Y09_SKU_CHN_PRO  → 机型名 "A7"，可见 102 个应用
```

`/api/device/software` 的 `sku` 参数**必须与注册时一致**，否则 `403 SKU_MISMATCH`。
换机型就重新注册一台设备，一个 device_id 绑一个 SKU。

---

## 五、授权与下载的边界

列表里 102 个应用，99 个可下，3 个不可下：

| appid | 名称 | 原因 |
|---|---|---|
| 8000000000182379 | ASPN-番茄小说 | `authorized:false`，`download_url:""` |
| 3DF485A994A66BF0 | 作业精灵 | 同上 |
| 8001999000000021 | 密码锁 | 同上 |

**关键判据是 `download_url` 是否为空**，不是 HTTP 状态码。
`download_url` 为空时请求该路径会回落到站点 HTML（761 字节的 SPA 页面），
HTTP 依然返回 200 —— 如果只看状态码，会把 HTML 当成安装包存下来。

这三款是付费应用，未购买就没有下载令牌。免费应用全部可下。

---

## 六、产物

### 客户端 `tools/pstore_client/pstore_client.py`

```bash
# 注册新设备
python pstore_client.py --activate --sku OVERHEAD_Y09_SKU_CHN_PRO

# 列应用
python pstore_client.py --list

# 批量下载（断点续跑，已存在且大小匹配就跳过）
python pstore_client.py --download-all --out pstoredownload

# 单个
python pstore_client.py --download 8002048151526020
```

设备凭据存 `tools/pstore_client/device.json`（device_id / secret_key / sku）。

### 下载结果 `pstoredownload/`

- **99 个包，256.9 MB，全部通过官方 sha256 校验**
- zip 完整性 99/99
- 72 个含 `.js.bin`（QuickJS 字节码），99 个含 `manifest.json`
- 分类：游戏 37 / 工具 22 / 娱乐 14 / 生活 12 / 教育 7 / 系统增强 2 / 未分类 5

最大的几个：

| 应用 | 版本 | 大小 |
|---|---|---|
| AI助手-内置API | 2.9.29 | 34.7 MB |
| 万象词库(Rime) | 1.0.0 | 33.0 MB |
| 文件传输助手 | 0.6.3 | 24.8 MB |
| 悬浮球 | 1.4.27 | 20.4 MB |
| 割绳子 | 0.12.4 | 20.0 MB |

---

## 七、对开发的用处

拿到真实安装包后，`manifest.json` + `.js.bin` 就是**官方参考实现**：

- 可以直接对照 `manifest.json` 的字段集合，确认我们自己打包时漏了什么
- `.js.bin` 是 v1 字节码，用 `tools/analyze/qjs_atoms_v1.py` 解 atom 表
- 想学某个 API 怎么调（比如 `shellExec`、`writeTextFile`、`signRequestHeaders`），
  直接翻对应应用的 atom 表比猜快得多

`store` 自身那个包（`8001782559140681`）不在这个机型的授权列表里，
要拿它的字节码得走 `/api/public/store/download`（公开端点，无需签名）。

---

## 八、X7P 机型拉取 `pstoredownloadrk/`

`releases/x7p/pstore-glibc-X.amr` 的 X7P 版本用另一个 SKU：

```
OVERHEAD_Y02_SKU_CHN_PLUS  → 机型名 "X7P"，可见 165 个应用
```

设备凭据单独存 `tools/pstore_client/device_x7p.json`，批量脚本
`tools/pstore_client/fetch_x7p.py`：

```bash
python tools/pstore_client/fetch_x7p.py --out pstoredownloadrk
```

结果 **`pstoredownloadrk/`**：

- 156 个包，884.8 MB，sha256 与官方 `checksum` 全部一致，zip 完整性 156/156
- 9 个 `download_url` 为空（未授权，没下载）：ASPN-番茄小说、作业精灵、多闪、
  密码锁、投屏、看剧AI、秒表、笔上抖音、笔上远控
- 分类：游戏 47 / 工具 41 / 娱乐 27 / 生活 18 / 教育 9 / 系统增强 5 / 未分类 9
