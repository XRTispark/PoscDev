# 笔上 WorkBuddy 开发规格（v0.2.0）

> S6P / CV1826 词典笔上的 WorkBuddy 独立客户端：不依赖电脑客户端或网关，笔自己登录，
> 查看云端任务、发消息、切模型、提示词增强、看积分、签到。
> 账号：个人版；登录：手机扫码（设备码）。

---

## 1. 版本状态

| 项 | v0.1 | v0.2 |
|---|---|---|
| 登录（设备码扫码） | 可用 | 可用，补充 token/ticket 三种返回形态 |
| 手机验证码兜底 | 可用 | 可用（图形验证码时明确提示改扫码） |
| 会话/发消息/模型/积分/签到/任务 | 代码接好，接口未取证 | 同左，全部加了失败兜底与原文回显 |
| 页面渲染 | 登录页 render 错位于 methods（白屏） | **已修**，6 页渲染测试通过 |
| 本地验收 | 15 项接口测试 | **24 项**：接口 + 渲染 + 分片存储 |
| 包体 | 16.3 KB | 15.6 KB |
| S6P VM 验证 | 未做 | 框架已起，固件跑到系统 init；miniapp 服务未监听，未完成上屏验证（见 §5） |

产物：`projects/workbuddy-pen/workbuddy.0.2.0.amr`

---

## 2. v0.2 修复清单

1. **登录页白屏**：`render` 误写在 `methods` 里，页面无 render → 已移到组件顶层。
2. **鉴权头**：v0.1 有 Cookie 就不发 `Authorization`；v0.2 两者同时发送，业务接口两种鉴权都能走。
3. **Cookie 覆盖**：同名 Cookie（`__Host-wb_dev_auth`、`sid`）改为按名去重，不再无限拼接。
4. **设备码换登录态**：新增 `applyDeviceResult`，兼容 `access_token` / `token` / `ticket` 三种返回；
   不再用空 `session_state` 调 finalize。
5. **未捕获异常**：首页/对话/任务/我的的全部网络调用补 `catch`，不再出现静默失败。
6. **会话接口失败**：不再把整页错误置顶，改为「会话接口待取证」提示，签到/积分独立可用。
7. **对话**：进入已有会话时拉历史；增强支持撤销；网络失败插入提示气泡；草稿持久化。
8. **签到幂等**：服务端返回 already/done 时按「今日已签到」处理，不再报错。
9. **定时器**：验证码倒计时与扫码轮询在页面销毁时清理，避免后台空转。
10. **退出登录**：按 `wb_` 前缀清理存储（含分片），并清空内存。
11. `$page.$npage` 调用全部 try/catch，避免个别固件缺该对象时崩溃。
12. 版本号统一为 0.2.0（app.js / build.py / manifest）。

---

## 3. 接口事实

### 3.1 登录（已验证）

基址 `https://www.workbuddy.cn/auth-v2/realms/copilot`

```
POST /signin/device-auth/authorize   {}                    → {user_code, expires_in, poll_interval_sec} + Set-Cookie
POST /signin/device-auth/status      {}  (带上面 Cookie)    → {status:"pending"} → 授权后令牌
手机确认：微信小程序 wx907c65e5e107ddcf / subpackages/login/h5-auth/index?user_code=...
```

验证码兜底：

```
GET  /signin/phone/login?platform=web&redirect_uri=...&state=...  → {session_state}
POST /signin/phone/sms       {session_state, phone}                → ok / cooldown / captcha_required
POST /signin/phone/verify    {session_state, phone, sms_code}      → ready_to_login + ticket
GET  /signin/finalize?ticket=&response_type=token&session_state=   → access_token ...
```

已知限制：`captcha_required` 需要图形验证，笔无 canvas，只能改扫码。

### 3.2 业务（待取证）

根域 `/api/v2/auth/userinfo` 实测 404，业务 host 需一次真实 HAR 才能锁定。当前按网页产物里的形态请求：

- 会话：`GET /api/v2/conversation/list`、`GET /api/v2/conversation/messages`
- 模型：`GET /api/v2/models`
- 发消息：`POST /api/v2/engines/chat/infer`，`stream:false`
- 积分：依次探测 `/billing/meter/balance|credit|summary`
- 签到：`POST /billing/meter/daily-checkin`
- 任务：官方 OpenAPI `GET /v2/enterprises/{eid}/managedagent/scheduled-tasks`（`X-Api-Key`）

---

## 4. 工程与验收

```
projects/workbuddy-pen/
├─ app.js      # 工具/存储/AUTH/HTTP/API/6 页/装配
├─ build.py    # 明文 JS 打包（无 qjsc）
└─ workbuddy.0.2.0.amr
```

- appid `8001793430497131`，`single-js-bundle: true`，`props.addDesktop` 32 键（含 plum）
- 构建：`python3 build.py`；体检：`python3 tools/rebuild/amr_lint.py workbuddy.0.2.0.amr`
- 无头验收：`node /tmp/wb_v02_test.js`（mock `$falcon`，24 项：登录、Cookie、发消息、积分、签到幂等、任务、分片存储、6 页渲染）

真机/VM 待验：

1. 桌面点击能启动，不黑屏。
2. 扫码页出二维码，`[WB] device authorize ... cookie=yes`。
3. 手机确认后进首页；杀进程重进仍登录。
4. 发消息有完整回复；积分、签到与网页一致。

---

## 5. S6P VM 验证记录（2026-12-24）

已完成：

- 克隆 `penosext/dictpen-vm`；apt 安装 `qemu-system-arm` / `qemu-utils`；
- `bootstrap.py --only firmware-s6pro` 下载 1.5 GB 固件，MD5 `6e3b2107...` 校验通过；
- 内核 `6.1.0-50-arm64`、busybox、arm64 rootfs、ssh key、initramfs 构建完成；
- `dpctl up --pack s6pro --display none` 能启动，guest 走完 init、S00replace、dropbear、
  `miniapp.real` 进程存在，`/dev/fb0` = bochs-drm 640×260、stride 2560。

未完成：

- `miniapp_cli install` 返回 `Error connect`；`/proc/net/tcp` 只有 :22，miniapp 的 HTTP
  服务始终未监听，QEMU screendump 全黑（563 B）。判断为当前无 KVM 的纯 TCG + headless
  环境下 UI 栈未起来，**不作为上屏验证依据**。
- 需要在一台带 KVM/图形环境的机器上按下列步骤复验。

```bash
python scripts/dpctl.py up --pack s6pro
python scripts/dpctl.py put workbuddy.0.2.0.amr /tmp/
python scripts/dpctl.py sh -c "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs miniapp_cli install /tmp/workbuddy.0.2.0.amr"
python scripts/dpctl.py sh -c "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs miniapp_cli start 8001793430497131 index"
python scripts/dpctl.py screenshot --out wb.png
```

---

## 6. 风险

| 风险 | 说明 | 处理 |
|---|---|---|
| 设备 `jsapi.http` 不返回 Set-Cookie | 设备码轮询缺 Cookie | 已检测并提示改验证码；首测看 `cookie=yes/no` |
| 设备码成功返回字段未知 | 可能不是 access_token | 兼容三种形态，失败显式提示 |
| 业务 host 未知 | 聊天/积分 404 | 集中端点，拿到 HAR 后改 `API` 一张表 |
| 第三方二维码服务 | 出码空白 | 同时显示 `user_code` 文本 |
| 长回答超 60s | 超时 | 保草稿、提示重试 |

---

## 7. 合规

仅服务账号本人；不内置任何 Cookie/Key；接口失效不绕过风控；不做多账号与积分交易。
