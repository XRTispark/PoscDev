# 笔上 WorkBuddy 开发规格（v0.1 草案，待评审）

> 目标：在 S6P（CVI / ARM32）词典笔上做一个**独立小程序**，不依赖电脑端 WorkBuddy 客户端或 DSH 网关，
> 直接用笔自身的网络完成：登录、查看云端任务、发消息、切换模型、提示词增强、查看积分、每日签到。
>
> 状态：规格阶段。文中「已核验」= 有官方文档或本仓库实测证据；「待取证」= 需先在真实账号上抓一次接口才能定稿。

---

## 1. 结论先行

三件事决定这个项目能不能成立，按风险从大到小：

| # | 关键问题 | 现状 | 结论 |
|---|---|---|---|
| 1 | 笔能不能自己登录 WorkBuddy | 网页登录是腾讯 OneID（微信扫码 / 手机验证码 / MFA），见 §4.1 | **可做，但要先取证**；扫码优先，短信兜底 |
| 2 | 笔能不能收到聊天回复 | 设备 `jsapi.http.request` **只返回完整响应，没有流式/SSE/WebSocket**；官方 ACP 对话必须走 SSE | 走网页会话的 **`stream:false`** 同步接口；ACP 路线需要云中转，不进 v1 |
| 3 | 积分 / 签到有没有文档接口 | 官方 OpenAPI 不含计费；社区抓到的签到接口需要**网页登录态 Cookie** | 与第 1 项共用同一份 Cookie，登录成功后即可覆盖 |

因此推荐架构只有一条主线：**笔 → `www.workbuddy.cn` 网页会话直连**。
官方 OpenAPI（`ck_` Key + ACP）作为「云端任务/模型列表」的备用数据源，不进 v1 主链路。

---

## 2. 功能范围

### 2.1 v1 必须做（P0）

| 功能 | 验收口径 |
|---|---|
| 登录 / 保持登录 | 笔上输入手机号+验证码（或扫码）后登录成功；重启应用仍是登录态 |
| 查看云端任务 | 列表显示任务名、状态、下次执行/最近执行时间；点开看最近一次执行结果 |
| 发消息 | 输入中文 → 发送 → 显示完整回复；失败可重试且不丢草稿 |
| 切换模型 | 拉模型列表，选中后新消息按新模型发送，选择持久化 |
| 提示词增强 | 输入框旁 ✨ 按钮，把当前草稿改写成更清晰的提示词，可撤销 |
| 查看积分 | 显示当前积分余额与今日是否已签到 |
| 每日签到 | 点击签到 → 返回获得积分/连续天数；重复点击给出「今日已签到」而不是报错 |

### 2.2 明确不做（v1）

- 不做文件/产物下载、附件上传、图片消息（笔无文件系统写入，`downloadFile` 语义受限）。
- 不做语音、不做富文本/Markdown 完整渲染（只做纯文本 + 代码块等宽）。
- 不做多账号、不做自动批量签到（只允许本人账号每日一次）。
- 不内置任何 API Key / Cookie；不把登录态写进包里。

---

## 3. 设备与工程约束（写代码前必读）

| 项 | 事实 | 影响 |
|---|---|---|
| 运行时 | QuickJS 20200705，`bigNum:false` | 不用可选链、`??`、顶层 await；ES5 写法最稳 |
| 视口 | 逻辑 960×400，实际屏 260×640，竖屏 | 字号 12–22px，单列布局，禁止横向滚动 |
| 渲染 | 无 canvas / WebGL / 音频；`image` 支持 http(s) 远程地址 | 二维码可直接显示远程图片 |
| 网络 | 只有 `$falcon.jsapi.http.request`（GET/POST + JSON body 已验证）、`downloadFile` | **无 SSE、无 WebSocket、无流式** |
| 存储 | `$falcon.jsapi.storage`，key/data 均为 string | 长文本要自己分片；跨页不共享内存 |
| 事件 | 点击不冒泡：`div` 与其 `text` 子元素都要绑 `@click` | 每个可点元素双绑 |
| 输入法 | CVI 库需为 `Spell` 版；`startTextEdit` 在本机不存在 | 用原生 `input`/`textarea` 组件，别调 `$npage.startTextEdit` |
| 日志 | `console.log` 不进 `logcat` | 只用 `console.warn/error`，统一前缀 `[WB]` |
| 安装 | 必须带 `LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs` | 见 §9 |

可复用资产：

- [projects/miniapp-template](file:///workspace/projects/miniapp-template) —— 纯 JS 包的最小骨架与 `build.py`。
- [work/dsh-miniapp-device/app.js](file:///workspace/work/dsh-miniapp-device/app.js) —— 单文件状态机 + `blocks → div/text/scroller` 渲染 + 手写 UTF-8 解码 + 轮询降级，已验证上机。
- [projects/omorashi/pages/index/index.js](file:///workspace/projects/omorashi/pages/index/index.js#L563-L570) —— 设备端 `POST + JSON body + headers` 的直接先例。
- [tools/rebuild/amr_lint.py](file:///workspace/tools/rebuild/amr_lint.py) —— 包结构体检。

---

## 4. 接口事实

### 4.1 登录（待取证，代码里必须做成可替换的适配层）

已核验的公开事实：

- 网页登录页 `https://www.workbuddy.cn/login/`，使用腾讯 **OneID**；支持微信扫码、手机验证码、邮箱、SSO，可能出现二次验证（MFA）与风控。
- 登录态是 `www.workbuddy.cn` 域下的 Cookie；网页版聊天在 `/chat/`，个人 API Key 在 `/profile/keys`。

三种实现路线，按推荐顺序：

| 路线 | 做法 | 优点 | 风险 |
|---|---|---|---|
| A 扫码 | 取登录二维码 URL（远程图片）→ 笔上 `image` 显示 → 轮询登录结果 → 拿 Cookie | 不用打字、绕开短信风控，最像「笔上独立登录」 | 二维码 ticket 与轮询接口待取证 |
| B 短信 | `发送验证码` → 输入 6 位 → `登录` → 拿 Cookie | 交互简单，笔上有数字键盘 | 可能触发滑块/MFA，笔上无解 |
| C 手动 Cookie | 设置页粘贴 Cookie 字符串 | 一定能通，适合开发期 | 依赖电脑取 Cookie，违背产品目标，只做调试入口 |

> 规格要求：登录实现放在 `login.js` 一个文件里，A/B/C 三种都保留，界面只暴露 A/B；C 藏在设置页「诊断」里。

### 4.2 官方 OpenAPI（已核验，稳定但覆盖不全）

- 前缀：`https://www.workbuddy.cn/v2/enterprises/{enterpriseId}/managedagent`
- 鉴权：个人 `ck_` Key → `X-Api-Key: <keyID>.<secret>`；应用 `pt_` Key → `Authorization: Bearer pt_...`
- 响应统一 `{code, data, msg, requestId}`，`code=0` 为成功

| 能力 | 方法 | 路径 | 备注 |
|---|---|---|---|
| 列出会话 | GET | `/sessions?AgentId=&pageSize=100` | 需 AgentId |
| 创建会话 | POST | `/agents/{agentId}/sessions` | **非幂等，会拉起沙箱并计费** |
| 消息事件 | GET | `/message-events` | 分页取历史 |
| 内置模型 | GET | `/builtin-models` | 模型列表的稳定来源 |
| 定时任务 | GET | `/scheduled-tasks` | 即「云端任务」；另有详情/日志/手动触发 |
| 用户级 token | POST | `/user-access-token` | 仅 ACP 数据面用 |

限制（决定它进不了 v1 主链路）：

- ACP 对话 = `GET` 建 SSE 流拿 `Acp-Connection-Id` → `POST` JSON-RPC（`initialize`/`session/load`/`session/prompt`）→ `DELETE`。
  **笔拿不到响应头、也读不了流**，所以「发消息」不能直连 ACP。
- 积分、签到不在 OpenAPI 里。
- 单个 `ck_` Key 只在签发环境有效；`enterpriseId` 对个人账号如何取值待确认。

### 4.3 网页会话接口（待取证，v1 主链路）

已从 `www.workbuddy.cn/chat/` 的前端产物里读到（仅证明存在，参数未验证）：

- 聊天：`POST /api/v2/engines/chat/infer`，`stream` 可为 `false`（前端代码里是 `stream:Boolean(t)`），带 `conversation_id`、`model`、`messages`。
- 取消：`POST /api/v2/engines/chat/cancel`。
- 用户信息：`GET /api/v2/auth/userinfo`。

待取证清单（M0 的交付物）：

1. 登录：发码、校验、Cookie 名称与有效期、刷新方式、MFA 触发条件。
2. 会话列表、单个会话消息（分页/增量）。
3. 发消息 `stream:false` 的完整请求/响应样例，以及长回答耗时上限。
4. 模型列表与「当前模型」字段；切换模型是会话级还是请求级。
5. 积分余额、签到状态、签到（含重复签到返回）。
6. 云端任务列表/详情（确认网页版是否存在；不存在则回落到 OpenAPI）。
7. 提示词增强：是否存在独立接口；没有就按 §6.5 在本地实现。

### 4.4 签到（社区信息，未自测）

```
POST https://www.workbuddy.cn/billing/meter/daily-checkin        body {}（JSON）
POST https://www.workbuddy.cn/v2/billing/meter/checkin-activity-status
```

返回形如 `{"code":0,"msg":"OK","data":{"credit":100,"streak_days":1,"is_streak_day":false}}`。
必须用网页登录 Cookie；`GET` 会 404。M0 需复核路径前缀（`/billing` 与 `/v2/billing` 两套说法都要试）。

---

## 5. 架构

```
┌──────────────── 词典笔（纯 JS 小程序，无原生库） ────────────────┐
│  app.js            应用壳：$falcon.App / BasePage / 路由          │
│  pages/login.js    登录（扫码 / 短信 / Cookie 调试）              │
│  pages/home.js     会话列表 + 积分条 + 签到入口                    │
│  pages/chat.js     对话：消息流、模型切换、发送、增强              │
│  pages/tasks.js    云端任务列表 / 详情 / 执行结果                  │
│  pages/me.js       账号、积分、签到、诊断、退出                    │
│  lib/http.js       wbRequest：UTF-8 解码、Cookie、超时、重试        │
│  lib/store.js      storage 封装 + 分片 + 跨页重读                  │
│  lib/api.js        端点表（全部集中在这里，便于取证后替换）          │
│  lib/ui.js         blocks → div/text/scroller 渲染器               │
└───────────────────────────┬─────────────────────────────────────┘
                            │ HTTPS（Cookie）
                  https://www.workbuddy.cn
```

设计要点：

1. **不用 Vue 工程**。6 个页面 + 状态机，用 DSH 同款 `view() → blocks → render()` 更省心，也不需要 qjsc：直接放明文 `.js`，设备运行时两种都认。
2. **端点集中**：`lib/api.js` 只有一张表；取证后改这一处，业务代码不动。
3. **网络只走一个出口**：`wbRequest()` 统一处理 Cookie、`{code,data}` 拆包、401 跳登录、429 退避、超时回落缓存。
4. **无流式**：聊天请求设 `stream:false`，单次超时 60s，UI 显示「正在思考…」并允许取消；超时不清空草稿。
5. **离线降级**：会话列表、消息、积分、任务各存一份快照，断网时只读展示并标注「离线」。

---

## 6. 页面与交互

### 6.1 登录页

- 标题「WorkBuddy」+ 副标题「笔上独立登录」。
- 手机号输入框（数字键盘）→ 「获取验证码」按钮，60s 倒计时。
- 验证码输入框（6 位）+ 「登录」。
- 下方文字按钮「微信扫码登录」，切到二维码视图：`image` 加载远程二维码 + 「刷新二维码」+ 轮询状态。
- 勾选「已阅读并同意服务协议」才能提交（与官方一致）。
- 失败提示区分：验证码错误 / 需要二次验证（提示改用扫码）/ 网络不可达。

### 6.2 会话列表（首页）

- 顶栏：左「WorkBuddy」，右「积分 1234」胶囊（点击去「我的」）。
- 今日未签到：顶栏下方一条 36px 的签到条「今日签到 +25 积分 →」。
- 列表项：标题（超长截断）、最后一条消息摘要、更新时间；点击进入对话。
- 底部「＋ 新对话」；下拉/按钮「刷新」。
- 状态：加载中 / 空 / 离线（显示缓存 + 灰条）/ 401（跳登录）。

### 6.3 对话页

- 顶栏：返回、会话标题、右侧「模型：xxx ▾」。
- 消息区 `scroller`：用户消息右对齐、助手左对齐；纯文本按 20px 行高折行；代码块用等宽字体 + 灰底。
- 底部输入区（固定 84px）：`textarea` + 「✨」+「发送」。
- 发送中：气泡末尾显示「…」；可点「停止」（调 cancel 接口）。
- 长按消息复制（`$falcon` 无剪贴板则跳过，v1.1 再定）。

### 6.4 模型选择

- 底部弹出列表（不超过一屏，可滚动），每项：名称 + 能力标签；当前项高亮。
- 选择后写 `wb_cur_model`，下次发消息带上；若接口是会话级，选择时立即调用切换接口并提示。

### 6.5 提示词增强

- 首选：如果 M0 找到官方增强接口，直接调用。
- 兜底（本地规则，不花积分）：把草稿按「背景 / 目标 / 约束 / 输出格式」四段模板重排，并去掉口语填充词。
- 增强结果放入输入框，旁边出现「撤销」保留原文 30s。

### 6.6 云端任务

- 列表：任务名、状态（启用/暂停）、下次执行时间、最近一次结果（成功/失败）。
- 详情：提示词摘要、时间规则、最近 5 次执行日志（时间 + 结果 + 摘要）。
- 操作：「立即执行」（v1 可选，需确认接口与计费影响）。

### 6.7 我的

- 账号：昵称 / 手机号打码 / 套餐。
- 积分卡片：当前积分、今日签到状态、连续签到天数。
- 签到按钮：已签到则置灰并显示「今日已签到 +N」。
- 诊断：当前端点、Cookie 到期时间、最近 10 条 `[WB]` 日志、清空登录态。
- 退出登录：清 storage 全部 `wb_*` 并回到登录页。

---

## 7. 数据与状态

| key | 内容 | 备注 |
|---|---|---|
| `wb_auth` | Cookie 字符串 + 获取时间 + 过期时间 | 敏感，禁止打印完整值 |
| `wb_user` | 用户信息 JSON | 昵称、套餐、积分缓存 |
| `wb_models` | 模型列表缓存 | 24h |
| `wb_cur_model` | 当前模型 id | 用户选择 |
| `wb_sessions` | 会话列表快照 | 离线用，最多 30 条 |
| `wb_msgs_<id>` | 单个会话最近 50 条 | 分片存储 |
| `wb_tasks` | 任务列表快照 | 离线用 |
| `wb_credits` | 积分 + 签到状态 | 带更新时间 |
| `wb_draft` | 未发送草稿 | 退出不丢 |

规则：

- 所有 key 以 `wb_` 开头，退出登录按前缀清理。
- 单值 > 8KB 自动切片 `key#0..n`，读时拼回。
- 每个页面 `onShow` 都重新 `store.init()`，因为各页是独立 JS 上下文。

---

## 8. 错误与边界

| 场景 | 处理 |
|---|---|
| 401 / 登录态失效 | 清 `wb_auth`，跳登录页，提示「登录已过期」 |
| 403（企业/身份不符） | 提示「当前账号无权访问该工作空间」，不重试 |
| 429 | 指数退避（60s、120s、300s），期间禁用发送按钮 |
| 请求超时 | 保留草稿，显示「网络超时，点击重试」；不自动重发（避免重复扣积分） |
| 重复签到 | 按成功展示「今日已签到」，不弹错误 |
| 长回答超 60s | 断流提示「回答较长，请稍后在网页端查看」，并提供刷新拉历史 |
| 无网络 | 显示缓存快照 + 顶部灰条「离线模式」 |

---

## 9. 工程与构建

新建 `projects/workbuddy-pen/`：

```
workbuddy-pen/
├─ app.js                 # App + BasePage + 页面注册
├─ pages/{login,home,chat,tasks,me}.js
├─ lib/{api,http,store,ui}.js
├─ app_icon.png
├─ build.py               # 复制 projects/randompic/build.py，去掉 qjsc 分支
└─ workbuddy.1.0.0.amr    # 产物（不入库）
```

- manifest：`appName=笔上WorkBuddy`、`version=1.0.0`、`appid=8001793430497131`（待确认未被占用）、
  `quickjs={version:'20200705',bigNum:false}`、`props.addDesktop` 32 键全 true、`cert` 自动算。
- 打包：明文 JS，不用 qjsc；`cert` 覆盖除 `manifest.json`/`app_icon.png` 外全部文件。
- 本地构建：`python3 projects/workbuddy-pen/build.py`；体检：`python3 tools/rebuild/amr_lint.py <amr>`。
- 上机：

```bash
adb push workbuddy.1.0.0.amr /tmp/
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/workbuddy.1.0.0.amr"
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli start 8001793430497131 index"
adb logcat -s miniapp | grep "\[WB\]"
```

---

## 10. 里程碑

| 阶段 | 交付 | 完成判据 |
|---|---|---|
| **M0 取证** | `docs/笔上WorkBuddy-接口取证.md`：每项接口的 curl + 真实响应（脱敏） | 登录、会话、发消息、模型、积分、签到、任务 7 组全部有样例 |
| **M1 骨架** | 5 页占位 + `build.py` + 可安装的 amr | `amr_lint` 通过，笔上能打开并翻页 |
| **M2 登录** | 扫码/短信登录、Cookie 持久化 | 杀掉应用重进仍是登录态 |
| **M3 会话与发消息** | 列表、历史、发送、取消、失败重试 | 中文提问能拿到完整回复，草稿不丢 |
| **M4 模型与增强** | 模型列表/切换、✨ 增强 | 切换后请求体模型字段变化 |
| **M5 积分与签到** | 余额、签到、连续天数 | 当日第二次签到展示「已签到」 |
| **M6 云端任务** | 列表/详情/日志（可选立即执行） | 与网页/客户端显示一致 |
| **M7 回归** | 安装包 + 使用说明 + 已知问题 | 冷启动 → 登录 → 发消息 → 签到全链路无黑屏 |

---

## 11. 风险清单

| 风险 | 影响 | 缓解 |
|---|---|---|
| OneID 风控 / MFA | 笔上无法完成登录 | 扫码优先；保留 Cookie 调试入口 |
| 网页内部接口变更 | 功能整体失效 | 端点集中 + 版本探测 + 明确报错文案 |
| Cookie 有效期短 | 频繁重登 | 记录到期时间，提前提示；能刷新就刷新 |
| 长回答无流式 | 体验差、易超时 | `stream:false` + 60s + 取消 + 历史回拉 |
| 积分/签到接口未文档化 | 可能随时变 | M0 先验证；失败只降级该卡片，不影响聊天 |
| 云端任务仅客户端可见 | 网页取不到 | 回落 OpenAPI `scheduled-tasks`（需 `ck_` + `enterpriseId`） |
| 小屏信息密度 | 列表/消息拥挤 | 单列、字号阶梯、摘要截断、每条消息最多 6 行折叠 |

---

## 12. 需要产品侧确认（影响 M0 取证方向）

1. **账号形态**：个人 Free/Pro，还是企业账号？企业账号才有稳定的 `enterpriseId` 与 OpenAPI 任务接口。
2. **登录优先级**：接受「手机扫码登录」作为主路径吗？（短信可能被风控拦，笔上无解）
3. **提示词增强**：允许调用模型改写（消耗积分），还是只做本地模板改写（免费）？
4. **云端任务**：指客户端里的「定时任务/自动化」，还是会话产生的任务记录？
5. **能否提供一次真实账号的抓包**（浏览器 DevTools 导出 HAR，脱敏后给我）：这是 M0 唯一硬前置。
6. **appid / 图标 / 名称**：`8001793430497131` 是否可用；桌面显示名是否就叫「笔上WorkBuddy」。

---

## 13. 合规边界

- 只服务账号本人，不做多账号、不做代签、不做积分交易。
- 不在仓库或安装包里放任何 Cookie、Key、手机号。
- 内部接口仅用于个人设备上的自用客户端；接口变化导致失效时不做绕过风控的实现。
