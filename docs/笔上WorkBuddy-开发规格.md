# 笔上 WorkBuddy 开发规格

> 在 S6P（CVI / ARM32）词典笔上做独立小程序：不依赖电脑客户端/网关，笔自己登录 WorkBuddy，
> 查看云端任务、发消息、切换模型、提示词增强、看积分、每日签到。
>
> 决策（已确认）：**个人版账号**；**手机扫码**为主登录方式。登录实现采用「设备码 + 手机微信确认」，
> 不是 OAuth 网页扫码（笔拿不到回调 code，见 §4.1）。

---

## 1. 现状

| 项 | 状态 |
|---|---|
| 登录（扫码/设备码） | **已实现**，端点已用真实请求验证 |
| 手机验证码登录 | 已实现（接口参数齐全；可能触发图形验证，笔上无解，只作兜底） |
| 工程骨架 / 打包 | **已完成**：`projects/workbuddy-pen`，产物 16.3 KB，lint 通过 |
| 会话列表 / 发消息 / 模型 / 积分 / 签到 / 任务 | 代码已接好，**业务接口 host 未取证**（根域 `/api/v2/*` 返回 404） |

---

## 2. 范围

### v1 必须
登录与保持登录、云端任务列表、发消息（非流式）、切换模型、提示词增强、积分余额、每日签到。

### 不做
文件/产物下载、附件、图片消息、语音、完整 Markdown、多账号、自动批量签到、内置任何 Key/Cookie。

---

## 3. 设备约束

| 项 | 事实 | 影响 |
|---|---|---|
| 运行时 | QuickJS 20200705 | 保守 ES 写法 |
| 视口 | 逻辑 960×400；屏 260×640 竖屏 | 单列、字号 11–24px |
| 渲染 | 无 canvas；`image` 支持 http(s)/data/base64 | 二维码可用远程图片或 data URI |
| 网络 | 仅 `jsapi.http.request`（GET/POST+JSON），**无 SSE/WS/流式** | 聊天必须 `stream:false`；ACP 不可直连 |
| 存储 | string，跨页不共享内存 | 自建分片 + 每页重读 |
| 事件 | 点击不冒泡 | 可点元素与其文本子节点都绑 click（已在 `ui.tap` 递归处理） |
| 日志 | `console.log` 不入 logcat | 只用 `console.warn`，前缀 `[WB]` |

---

## 4. 接口

### 4.1 登录（已验证）

基址：`https://www.workbuddy.cn/auth-v2/realms/copilot`

| 步骤 | 请求 | 响应 |
|---|---|---|
| 1 取设备码 | `POST /signin/device-auth/authorize`，body `{}` | `{user_code, expires_in:600, poll_interval_sec:2, request_id}` + **Set-Cookie `__Host-wb_dev_auth=...`（HttpOnly）** |
| 2 手机确认 | 微信小程序 `wx907c65e5e107ddcf`，路径 `subpackages/login/h5-auth/index?user_code=...` | 用户在手机上确认 |
| 3 轮询 | `POST /signin/device-auth/status`，body `{}`，**必须带步骤 1 的 Cookie** | `{status:"pending"}` → 授权后返回令牌（具体字段待真机确认） |

为什么不用网页扫码登录：`GET /signin/wechat/login` 返回的 `qrcode_url` 是 `open.weixin.qq.com` 的 OAuth 授权链接，
扫码后 `code` 通过浏览器回调获得；笔只显示图片，收不到 `code`，`GET /signin/verify` 会一直
`invalid request`。设备码流程正是桌面端在用的免回调方案。

手机验证码接口（兜底，已验证路径）：

- `GET /signin/phone/login?platform=web&redirect_uri=...&state=...` → `{session_state}`
- `POST /signin/phone/sms` `{session_state, phone}` → `ok` / `cooldown` / `captcha_required`
- `POST /signin/phone/verify` `{session_state, phone, sms_code}` → `ready_to_login` + `ticket`
- `GET /signin/finalize?ticket=&response_type=token&session_state=` → `{access_token, refresh_token, expires_in, enterprise_id}`

风险：`captcha_required` 需要图形验证（hCaptcha），笔上没有 canvas，直接提示改用扫码。

### 4.2 业务（待取证）

根域 `/api/v2/*` 实测 404，说明网页会话 API 不在 `www.workbuddy.cn` 根路径（或需专用子域）。
已在前端产物中读到但未验证的参数形态：

- 发消息：`POST /api/v2/engines/chat/infer`，`stream` 可为 `false`，带 `conversation_id`、`model`、`messages`
- 取消：`POST /api/v2/engines/chat/cancel`
- 用户：`GET /api/v2/auth/userinfo`
- 签到：`POST /billing/meter/daily-checkin`（body `{}`）、`POST /billing/meter/checkin-activity-status`
- 积分：未找到文档；代码按 `/billing/meter/balance|credit|summary` 依次探测

**唯一硬前置**：一次真实账号的 DevTools HAR（脱敏），用于锁定上述 host、路径、请求体与返回体。

### 4.3 官方 OpenAPI（可选增强）

- 前缀 `/v2/enterprises/{enterpriseId}/managedagent`
- 鉴权 `X-Api-Key: <ck_id>.<secret>`（个人 Key，`workbuddy.cn/profile/keys`）
- 已用于：云端任务 `GET /scheduled-tasks`；模型 `GET /builtin-models`
- 聊天 ACP 需 SSE，笔不可直连，v1 不用

---

## 5. 工程

```
projects/workbuddy-pen/
├─ app.js            单文件：工具/存储/AUTH/HTTP/API/6 个页面/装配
├─ build.py          明文 JS 打包（无 qjsc）+ 可选 --install
├─ app_icon.png      自动生成的占位图标
└─ workbuddy.0.1.0.amr
```

- appid `8001793430497131`，version `0.1.0`，`single-js-bundle: true`，`props.addDesktop` 32 键全开
- 页面：`index`（检查登录态）→ `login`（扫码/验证码）→ `home`（会话+签到条）→ `chat`（模型/✨/发送）→ `tasks`（OpenAPI 任务）→ `me`（积分/签到/Key 配置/日志）
- 存储：`wb_auth`（token+refresh+cookie+企业ID）、`wb_phone`、`wb_draft`、`wb_model`、`wb_ck`、`wb_eid`、`wb_log`；>6KB 自动分片
- 网络：`wbRequest` 统一 Cookie/Authorization、UTF-8 解码、`{code,data}` 拆包、超时、错误原文回显
- 构建：`python3 build.py`；体检 `python3 tools/rebuild/amr_lint.py workbuddy.0.1.0.amr`

---

## 6. 验收

本地（已完成）：`node --check`；mock `$falcon` 全链路 15 项通过（验证码登录、扫码轮询、设备码、
发消息、积分、签到、任务、存储分片）；打包 + lint 通过。

真机（待做）：
1. 桌面点击可启动，无黑屏。
2. 扫码页能出二维码；`adb logcat | grep "\[WB\]"` 中 `device-auth ... cookie=yes`。
3. 手机确认后 3 秒内进首页。
4. 杀进程重进仍是登录态（`wb_auth` 里的 Cookie 生效）。
5. 发消息能拿到完整回复；积分/签到数值与网页一致。

---

## 7. 风险

| 风险 | 影响 | 处理 |
|---|---|---|
| 设备 `jsapi.http` 不返回 `Set-Cookie` | 设备码轮询拿不到 Cookie，扫码登录失败 | 已加 `no_cookie` 检测并提示改用验证码；真机首测确认 |
| 设备码授权成功后的返回字段未知 | 无法落库 | 轮询兼容 `access_token/token/ticket` 三种形态；失败显式提示「待取证」 |
| 业务 API host 未知 | 聊天/积分不可用 | 需一次 HAR；代码已集中端点，替换一处即可 |
| 短信触发图形验证 | 验证码登录不可用 | 明确提示走扫码 |
| 长回答超过 60s | 超时 | 超时保草稿；后续做历史回拉 |
| 第三方二维码服务不可达 | 二维码空白 | 同时显示 `user_code` 文本；后续内置本地 QR 编码器 |

---

## 8. 合规

只服务账号本人；不做多账号/代签/积分交易；仓库与安装包不含任何 Cookie、Key、手机号；
接口失效时不做绕过风控的实现。
