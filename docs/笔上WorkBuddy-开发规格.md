# 笔上 WorkBuddy —— S6P / CVI 词典笔独立客户端规格（v0.2.0）

> 目标：在 S6P（CVI / ARM32）词典笔上不依赖电脑端 WorkBuddy 客户端/网关，独立完成登录、查看云端任务、发消息、切换模型、提示词增强、看积分、每日签到等基本功能。

## 1. 范围

| 功能 | 状态 | 说明 |
| --- | --- | --- |
| 设备码登录（手机微信扫码确认） | 已实现 | 主路径；`POST /auth-v2/realms/copilot/signin/device-auth/authorize` 取 `user_code` + `__Host-wb_dev_auth` Cookie，轮询 `.../status` |
| 手机验证码登录（兜底） | 已实现 | `GET /signin/phone/login` → `POST /signin/phone/sms` → `POST /signin/phone/verify` → `GET /signin/finalize` |
| 查看云端任务 | 已实现（端点待取证） | `GET /v2/enterprises/{eid}/managedagent/scheduled-tasks`（个人版 `ck_` Key + `X-Api-Key`） |
| 发消息 / 切模型 / 提示词增强 | 已实现（端点待取证） | `API.sessions/messages/models/sendMessage`，聊天显式 `stream:false` |
| 积分 / 每日签到 | 已实现（端点待取证） | `API.credits/checkin`，签到幂等 |
| 设置 / 诊断日志 / 退出登录 | 已实现 | 清除 `wb_` 前缀本地存储 |

账号类型：个人版；登录方式：手机扫码（设备码 + 微信小程序确认）为主，短信验证码兜底。

## 2. 设备约束（实测）

- 运行时：QuickJS 20200705，`single-js-bundle: true` 时框架只加载 **字节码 `app.js.bin`**（首字节 `0x01`），必须用 aiot 官方 `qjsc20200705` 编译；只放明文 `app.js` 会黑屏（`fpath(.../app.js.bin) open failed`）。无 canvas / 无 SSE / 无 WebSocket / 无流式。
- 逻辑屏：横屏 640×260（实际可用高度约 244px，登录页采用左右两栏布局，避免按钮/协议被裁切）。
- `$falcon.jsapi.storage` 仅 string，跨页不共享；单值有上限，>6KB 需分片（`storeGet/storeSet` 已实现 `chunked:` 分片）。
- `$falcon.jsapi.http.request` 不支持 SSE/流式，聊天统一 `stream:false`；实测请求期间会阻塞 JS 主线程（无外网时一次失败请求约卡 60s，日志 `Msg process take too many time (60xxx)ms`），因此页面先渲染加载提示再发请求。
- 点击事件不冒泡：`ui().tap()` 递归给子节点绑定 `on.click`（实测 `dpctl tap` 切换登录页签生效）。
- `console.log` 不进 logcat，`console.warn` 会进 `/userdata/applog/YD_PEN_APP.log`；诊断日志写内存 `DBG` + 本地存储，页面「我的 → 诊断日志」可见。
- 包名/AppID：`8001793430497131`；包名 `笔上WorkBuddy`；版本 `0.2.0`。
- 登录基址：`https://www.workbuddy.cn/auth-v2/realms/copilot`；微信小程序 `wx907c65e5e107ddcf`，路径 `subpackages/login/h5-auth/index?user_code=...`。
- 已知 404：`/api/v2/auth/userinfo`（v0.2 已容错，不阻塞首页）。

## 3. 工程

- `projects/workbuddy-pen/app.js`：单文件全部逻辑（工具/存储/鉴权/HTTP/API/UI 工厂/6 个页面/装配）。
  - 页面：`index`（检查登录态）、`login`（扫码/验证码）、`home`（积分/签到/入口/最近会话）、`chat`（发消息/切模型）、`tasks`（云端任务）、`me`（我的/诊断/退出）。
  - 测试导出：`globalThis.__WBPEN = { PAGES, API, AUTH, wbRequest, storeGet, storeSet, storeClear }`。
  - 可覆盖基址：`globalThis.__WB_BASE`。
- `projects/workbuddy-pen/build.py`：用 `qjsc20200705`（`vendor/aiot-vue-cli/.../bin/linux/qjsc20200705`，可用 `QJSC` 覆盖）把 `app.js` 编译为 `app.js.bin`，生成 `manifest.json`（`single-js-bundle: true`、`quickjs {version:'20200705', bigNum:false}`、`cert` 按 `app.js.bin` 的 size+md5、`addDesktop` 32 键全 true）+ 纯 Python 生成 `app_icon.png` → `workbuddy.0.2.0.amr`。
  - `--install`：经 adb 安装；`--icon`：重新生成图标。
- 产物：`projects/workbuddy-pen/workbuddy.0.2.0.amr`（约 19.8KB，含 `app.js.bin` 35.5KB 压缩）。
- 页面加载：`$falcon.__loadModuleDefault(file)` 需容忍 launcher 传入 `--index`（去掉前导 `-`）并回退到 `PAGES.index`，否则报 `cannot read property 'prototype' of null at __loadPage`。

## 4. 接口事实

### 4.1 登录（已验证）

- `POST /auth-v2/realms/copilot/signin/device-auth/authorize` `{}` → `{user_code, expires_in, poll_interval_sec}` + `Set-Cookie: __Host-wb_dev_auth=...`
- `POST /auth-v2/realms/copilot/signin/device-auth/status` `{}`（带 Cookie）→ `pending` → `scanned/confirmed` → token/ticket
- 手机扫码：微信小程序 `wx907c65e5e107ddcf` 打开 `subpackages/login/h5-auth/index?user_code=...`
- 验证码兜底：`GET /signin/phone/login`、`POST /signin/phone/sms`、`POST /signin/phone/verify`、`GET /signin/finalize?ticket=&response_type=token&session_state=`

### 4.2 业务（待真实抓包取证，端点集中在 `API`）

- 聊天：`POST /api/v2/engines/chat/infer`（`stream:false`）
- 会话：`/api/v2/conversation/list?page=1&pageSize=20`
- 签到：`/billing/meter/daily-checkin`
- 积分探测：`/billing/meter/balance|credit|summary`
- 云端任务：`/v2/enterprises/{eid}/managedagent/scheduled-tasks`（`X-Api-Key`）
- 用户信息：`/api/v2/auth/userinfo`（实测 404，容错）

## 5. 验收

1. `python3 build.py` 生成 `workbuddy.0.2.0.amr`，无报错。
2. S6P VM 中 `miniapp_cli install workbuddy.0.2.0.amr` 返回 `{"appid":"8001793430497131","ret":0}`。
3. `miniapp_cli start 8001793430497131 --index` 成功，页面渲染出登录页（标题 `WorkBuddy`、副标题 `笔上独立登录 · 不依赖电脑`、`手机扫码`/`手机验证码` 两个页签）。
4. 点击「手机验证码」能切换到手机号/验证码表单（验证点击绑定与页面状态切换）。
5. VM 无外网时，登录码请求失败应显示明确的失败提示，不白屏、不崩溃。
6. 真机/联网环境下完成设备码登录后，首页/对话/任务/积分/签到可用。

## 6. VM 验证记录（S6P，QEMU TCG）

环境：`dictpen-vm` 仓库 `s6pro` 包，宿主 2 核无 KVM，纯 TCG 冷启动约 10–15 分钟。

- 镜像：`S6-1-pro-ro-system_b.img` MD5 `6e3b2107e37be3dbccc203ac79cb0f33`；`S6-1-pro-ro-boot_b.img` MD5 `3f85a6da16fd0ec8a1afb67a5436f264`。
- 客机连接：SSH `root@127.0.0.1:2222`（密钥 `tools/ssh/id_devvm_ecdsa`）。
- 关键坑：
  - 客机无外网（宿主走代理），启动阶段 `getIpByUrl failed` / `getUUIDInfo` 超时，是冷启动慢的主因。
  - miniapp 框架主线程 JS 初始化 > 约 30s 会被 `libfalcon.so` 的 `JQuick::Watchdog` 判定 ANR 并自杀（`Blocked in handler on Main` → `Kill self after 1 second due to ANR`）。
  - 本 VM 验证时通过把 `libfalcon.so` 的 `JQuick::Watchdog::threadTimeout(int)`（文件偏移 `0x12ded0`，VA `0x12ded0`）入口 patch 为 `bx lr`（`1e ff 2f e1`）禁用看门狗，从而避免 HOME 初始化被误杀。
  - 客机执行慢循环命令（`grep -rl`、`for` 遍历）会占满 CPU 拖死框架；SSH 超时后必须清理残留进程。
- 验证结果（2026-12-25 18:15）：
  - `miniapp_cli install /tmp/workbuddy.0.2.0.amr` → `{"appid": "8001793430497131", "ret": 0}`。
  - `miniapp_cli start 8001793430497131 --index` → `{"ret": 0}`，应用成为前台（`home-index===topAppId===... change to 8001793430497131`）。
  - 首屏为 `index` 检查登录态（显示「未登录」），随即 `$falcon.navTo('login')` 进入登录页。
  - 截图（`miniapp_cli capture`，640×260）：
    - 扫码页：[workbuddy-vm-login-qr.png](img/workbuddy-vm-login-qr.png) —— 标题 `WorkBuddy`、副标题 `笔上独立登录 · 不依赖电脑`、页签 `手机扫码`/`手机验证码`、左栏二维码占位 + `刷新登录码`、右栏红色提示 `登录码获取失败：网络异常`（VM 无外网，预期）、协议勾选与页脚完整可见。
    - 验证码页：[workbuddy-vm-login-phone.png](img/workbuddy-vm-login-phone.png) —— 用 `dpctl tap 500 66` 点击页签后切换，手机号/验证码输入框、`获取验证码`、`登录` 按钮完整可见。
    - 最终版：[workbuddy-vm-login-final.png](img/workbuddy-vm-login-final.png)（协议文案单行显示）。
  - 日志：`/userdata/applog/YD_PEN_APP.log` 出现 `[WB] POST /signin/device-auth/authorize` 与 `[WB] device authorize user_code=none cookie=no`；无 `console.error`、无白屏、无崩溃。
  - 修复的 bug：① manifest 与包内容不符（只有明文 `app.js`）→ 改为 `qjsc20200705` 编译 `app.js.bin`；② `__loadModuleDefault` 对 `--index` 返回 null → 去前导 `-` 并回退 `PAGES.index`；③ 登录页超出 260px 高度导致按钮/协议被裁切 → 改为左右两栏紧凑布局。
  - VM 运维经验：重启 miniapp 前先删 `/var/run/miniapp-dbg.socket` 与 `/tmp/MiniappCreateFinishFlag`，否则新进程会停在 `hal_logger_init failed!`（主线程 futex 等待）；安装用 `miniapp_cli install` 覆盖即可，`uninstall` 会触发 `restartMiniapp` 导致框架重启（约 10 分钟）。

## 7. 风险

- 业务接口未真实抓包取证：会话/模型/聊天/积分/签到/任务端点可能 404 或字段不符，页面会显式报错。
- 设备无 SSE/流式，长回答需等待完整响应；HTTP 超时 15s。
- VM 无外网，只能验证 UI 与本地流程；登录与业务需真机联网验证。
- 设备时间/证书错误时 HTTPS 可能失败（`wbRequest` 已统一捕获并提示）。

## 8. 合规

- 仅使用用户本人账号与官方公开接口；不绕过登录校验、不抓取他人数据。
- 登录凭据仅保存在设备本地存储，退出登录清除 `wb_` 前缀数据。

## 9. 发布（v0.2.0）

- 发布包：`releases/apps/workbuddy.0.2.0.amr`（19817 B，本地保留，按仓库约定不入库）。
- 校验：`appid=8001793430497131`，`version=0.2.0`，包含 `app.js.bin`（35631 B，tag `0x01`，md5 `d6b95fee352c5f7063a8f4e4e0557814`）与 `app_icon.png`，`cert` 一致。
- 安装：`miniapp_cli install workbuddy.0.2.0.amr` 或 adb 推送后安装；桌面图标名「笔上WorkBuddy」。
- Git：源码、文档与 amr 产物随 `feat(workbuddy-pen)` 提交；发布标签 `workbuddy-0.2.0-cvi`。
