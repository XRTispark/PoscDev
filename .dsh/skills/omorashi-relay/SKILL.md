---
name: omorashi-relay
description: 开发与排障 omorashi.org 词典笔客户端（projects/omorashi）和 PC 端中转服务 tools/omor_relay：何时需要 relay、三条设备硬约束、/f 路径式端点、cookie 与 Cloudflare、静态闸门和打包流程。
---

# omorashi-relay：omorashi.org 客户端 + PC 中转

适用：改动或排障 `projects/omorashi/`（词典笔 QuickJS 小程序 `omorashi.1.0.0.amr`）与
`tools/omor_relay/`（PC 端 Python 中转）。目标设备为有道词典笔 S6P
（CVI cv182x / ARMv7 / **Buildroot 2021.05，不是 Android**）。
事实来源：`docs/omorashi客户端说明.md`、`docs/接力开发交接文档.md` §十·八·八（§5.4 行）、
`projects/omorashi/pages/index/index.js`、`tools/omor_relay/{relay,cookies,fetch,parse,_check_ui,test_parse}.py`。

## 为什么必须有 relay

`www.omorashi.org` 整站在 Cloudflare managed challenge 之后：实测纯 HTTP 库
（urllib / curl / curl_cffi 各种指纹）和 `--headless` 浏览器全部 403，
只有**有头 Edge + 独立 user-data-dir** 能过挑战拿到 `cf_clearance`。
设备跑不了 Edge，也存不住这套指纹状态（cf_clearance 绑 IP/UA/浏览器指纹且会过期），
且跨境网络不可靠。因此把「过 CF」固定在 PC 上：

```
电脑（Windows）                         词典笔
tools/omor_relay/relay.py :3080 ◀──HTTP── omorashi.1.0.0.amr
  ├ cookies.py  有头 Edge + CDP 过 CF      pages/index/index.js（单页 SPA）
  ├ fetch.py    带 cf_clearance 取页面     bridge.Shell / http.downloadFile
  └ parse.py    IPS 4.x HTML → JSON        openSystemVideo
        │ HTTPS
        ▼
  www.omorashi.org
```

relay 只监听局域网（`--host 0.0.0.0` 默认），并且只代理 `www.omorashi.org` 的
`/uploads/`、`/applications/.../attachment.php`、`/topic/`、`/forum/`、`/forums/`、
`/search/`、`/login/`、`/gallery/`、`/files/` 等前缀（`fetch.py` 的
`ALLOW_HOST` / `ALLOW_PREFIXES`，防 SSRF）。

客户端默认 relay 地址为 `http://192.168.101.31:3080`（`index.js` 的 `DEFAULT_RELAY`），
在「设置」页可改并写入 `$falcon.jsapi.storage`（key `omor_relay`）。

## 启动 relay 与 cookie

```powershell
cd tools\omor_relay
py -3 relay.py --port 3080                    # 首次启动自检会自动起 Edge 过挑战
py -3 relay.py --port 3080 --no-preflight     # 跳过启动自检（CF 有时很慢）
py -3 relay.py --refresh                      # 只刷新 cookie 后退出
py -3 cookies.py --force                      # cf_clearance 过期时手动重刷
```

- cookie 文件 `tools/omor_relay/.cache/cookies.json`；独立 Edge profile
  `.cache/edge_profile`；CDP 端口 `9334`。
- `cookies.py` 用 CDP `Network.getAllCookies` 抠 cookie 和 UA；只留 `omorashi.org` 域，
  必须含 `cf_clearance`，否则抛 `CookieError`。
- **cookie 需要用户提供**：`cookies.py` 只自动拿 `cf_clearance`；登录态（IPS 账号）
  由用户在客户端「设置」页输入，经 `/api/login` 表单登录写入 cookie 缓存。
  **不要编造账号、密码或 cookie，也不要把 cookie 写进仓库/聊天**；需要登录时请用户
  自己在 relay 的 Edge profile 或客户端设置页完成登录。
- relay 只服务 127.0.0.1 与局域网地址。设备提示「中转未连接」时，先在 PC 浏览器开
  `http://<PC 局域网 IP>:3080/api/health` 确认 `ok/cfOk/loggedIn`。

## 三条设备硬约束（都是踩出来的，禁止回退）

1. **`$falcon.jsapi.http.downloadFile` 会丢掉 URL 的 query**（实测网关收到空参数）。
   凡交给设备下载器/播放器的地址一律用**路径式**端点：
   `/f/img/<hex(url)>`、`/f/media/<hex(url)>`、`/f/attach/<id>/<hex(key)>/<name>`。
   `hex()` = URL 的 UTF-8 字节小写十六进制，纯 ES5 实现（设备无 Buffer/TextEncoder）；
   relay 端 `unhex()` 校验长度（<=8192）与 UTF-8，非法返回 400。
   `/api/img?u=` 只用于**显示**（jsapi http.request 不丢 query），不是下载/播放链路。
   `_check_ui.py` 有闸门：下载链路出现 `/api/(img|media|attach)?` 直接 FAIL。

2. **`bridge` 是模块不是全局**（`globalThis.bridge === undefined`）。
   必须 `import bridge from 'bridge';`，并且 qjsc 编译要 `-M bridge`。
   缺这行的后果：`shell()` 恒 `null`、`sizeOf()` 恒 `0`，保存链路整体静默失效、不报错。

3. **设备是 Buildroot 不是 Android**：无 `am`、无 `curl`（只有 busybox `wget`），
   也没有可用的 `<input>` 标签。
   - 开视频唯一入口：`bridge.Shell.openSystemVideo(path)`，**吃本地路径不吃 URL**；
     流程是「先整包落盘 → 再交给系统播放器」。
   - 末路才是 `$falcon.navTo('falcon://8001661999525016/index', {})` 跳自带「视频播放器」。
   - 下载退路是 `wget -q --no-check-certificate -T 120 -O /tmp/...`（`saveFrom` 里）。
   - 输入法必须 `gm.startTextEdit(JSON.stringify({...}))` + `gm.textEditFinished` 回填；
     `$npage.startTextEdit` 在本机不存在（仅 legacy 兜底）。
   - 点击不冒泡：容器与 `text` 子元素都要绑 click。

## relay 端点表

JSON 端点（错误一律 **HTTP 200 + `{ok:false,error,message}`**，设备只判 `ok`）：

| 端点 | 说明 |
| --- | --- |
| `GET /api/health`（也是 `/`） | `ok/cfOk/loggedIn/user/version/detail` |
| `GET /api/forums` | 分区 → 板块树（`sections[].forums[]`） |
| `GET /api/forum?id=&slug=&page=` | 板块话题列表（id 必填，缺了 400） |
| `GET /api/topic?id=&slug=&page=` | 话题正文（`posts[].images/videos/files`） |
| `GET /api/search?q=&type=forums_topic&page=` | 搜索；**`type` 必填**（客户端固定传 `forums_topic`），缺了会「解析失败」 |
| `GET /api/img?u=<url>` | 代理图片（**仅显示**用，jsapi http 不丢 query） |
| `GET /api/media?u=<url>` | 代理视频，支持 `Range` |
| `GET /api/attach?id=&key=&name=` | 登录附件 |
| `GET /api/page?u=<url>` | 通用页面代理 |
| `POST /api/login` `{auth,password}` | 表单登录（csrfKey 从 `/login/` 页解析），写入登录 cookie |
| `POST /api/logout` / `POST /api/refresh` | 会话维护 |

路径式端点（给设备下载器用）：

| 端点 | 说明 |
| --- | --- |
| `GET /f/img/<hex(url)>` | 图片，**实测 200** |
| `GET /f/media/<hex(url)>` | 视频，**实测 Range 206**（`bytes 0-2047/78200684`） |
| `GET /f/attach/<id>/<hex(key)>/<name>` | 附件，需登录；未登录返回 `{"ok":false,"error":"login_required"}`（符合预期） |

`/f/*` 的 hex 段由 `relay.py` 的 `Handler.do_GET` 解析；未知路径 404；
媒体 `Content-Type` 用 `EXT_CT` 扩展名兜底（站点有时不给对类型），并回 `Accept-Ranges: bytes`。

## 客户端功能结构

`projects/omorashi/pages/index/index.js` 单页状态机，`view` ∈
`home / forum / topic / viewer / settings / search / player / probe`，
逻辑宽 1020（`$falcon.env.screenWidth` 兜底）：

- **home**：板块树（`/api/forums`）
- **forum**：话题列表 + 翻页（`/api/forum`）
- **topic**：楼层，图片网格、视频行（`/api/topic`；解析 `data-src`、`data-video-src`、`<video>`）
- **viewer**：全屏看图，`translate()+scale()` 挂在包裹 div 上（直接给 image 传 style 不生效），
  双指缩放/拖动/左右切换；保存用 `/f/img/<hex>`（`saveCurImage`）
- **search**：系统输入法输入，`/api/search?...&type=forums_topic`
- **settings**：relay 地址、登录、清缓存
- **player**：`playVideo` → `saveFrom(/f/media/...)` 落盘 `/userdisk/Favorite/Videos` →
  `openSystemVideo(path, false)`；直链失败再试 `/f/attach`
- **probe**：设备能力自检（bridge 模块表、http.request、openSystemVideo 等）

保存链路（`saveFrom`）：
```
downloadFile({url:'<relay>/f/img/<hex>'})   # 返回 LRU 缓存路径（savePath 被忽略）
  → cp 到 /userdisk/Favorite/Pictures 或 /userdisk/Favorite/Videos
  → shell `wc -c` 校验 >0 才算成功，toast 报 KB
失败 → wget -q --no-check-certificate -T 120 -O /tmp/...（唯一退路）
```

## 自检闸门

```powershell
py -3 tools\omor_relay\test_parse.py                                   # parse 离线单测（对着 work/omor_probe 真实 HTML）
cd projects\omorashi; py -3 ..\..\tools\omor_relay\_check_ui.py        # 静态闸门，必须在 projects/omorashi 下跑
```

`test_parse.py` 离线跑，不联网；可 `--probe DIR` 换样本目录。
`_check_ui.py` 检查：style 类名是否都有定义、是否混入 ES6（`=>` / 模板串 / `let` / `const`）、
`_vm.x` 是否有未定义引用，以及三条硬约束：`import bridge`、无 `am start`、
无 `curl`、下载链路必须 `/f/` 路径式端点、`openSystemVideo` 传本地路径。
**闸门 FAIL 就不能打包**。最近一次全绿：`style keys=65 / used classes=49 / MISSING=[] / es6=[] / GATES=PASS`。

## 构建与产物

```powershell
cd projects\omorashi
py -3 build.py              # qjsc 编译 + 打包 omorashi.1.0.0.amr
py -3 build.py --install    # 再 push/install/start 到设备（需 adb.exe 在线）
```

- `build.py` 用 `qjsc20200705.exe -m -M bridge -N <cname> -o x.c -c <name>` 编译
  `app.js` 与 `pages/index/index.js`；从 C 里提 `const uint8_t[]` 字节为 `*.js.bin`。
- **首字节必须是 `0x01`**（字节码版本），否则 `build.py` 直接 SystemExit。
- zip 包内容：`manifest.json` + `app.js.bin` + `index.js.bin`（+ `libs/libjsapi_bridge.so`，若
  `E:\A CODING\LoliCVi\work\loli_ref\libjsapi_bridge.so` 存在）。
- `manifest.json` 的 `props.addDesktop` 必须齐全；缺了会 `props=null`，从桌面点击启动黑屏。
- 当前产物：**`omorashi.1.0.0.amr` ≈ 2,796,528 B**（`index.js.bin` 39,012 B，首字节 `0x01`）。
- 装包：`adb push` → `/usr/bin/miniapp_cli uninstall/install/start`，需
  `LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs`；`build.py` 里 `ADB = E:\A DL\adb.exe`。

> 状态：**代码与 relay 均已通，但整条链路尚未上机**（设备离线，`adb devices` 为空）。
> 播放、保存、IME、手势都待真机验证；别在回复里说「已上机/已验证」。

## 常见问题（坑）

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| 全站 403 / 挑战页 | `cf_clearance` 过期或 relay 没起 | `cookies.py --force` 或 `relay.py --refresh`；确认 Edge 有头、独立 profile |
| `/api/health` 的 `detail=cf_expired` | CF 挑战失败/expired | 重刷 cookie；`fetch.raw` 遇 403 会自动 `ensure(force=True)` 重试一次 |
| 图片/视频保存 400 或空 | 下载链路用了 `/api/img?u=` 等 query 端点，query 被丢 | 改用 `/f/img/<hex>`、`/f/media/<hex>`；跑 `_check_ui.py` |
| 保存静默失败、`sizeOf` 恒 0 | 漏 `import bridge from 'bridge'` 或 qjsc 没 `-M bridge` | 补 import 和编译参数；probe 页看 `bridge` 模块表 |
| 视频播放黑屏/没反应 | 把 URL 传给 `openSystemVideo`，或设备无 `am`/`curl` | 先落盘到 `/userdisk/Favorite/Videos` 再传本地路径；退路用 `wget` |
| 搜索「解析失败」 | `/api/search` 缺 `type` | 固定传 `type=forums_topic` |
| 附件 `login_required` | 游客只能看 `/uploads/` 公开媒体，`attachment.php` 需登录 | 让用户在设置页登录（需用户提供账号） |
| 首次请求 10~20s 才回 | CF 冷启动慢；客户端 `TIMEOUT_MS=20000` 勉强够 | 加大 `TIMEOUT_MS`，或先预热 `/api/health` |
| 大视频等待久 | `openSystemVideo` 不吃 URL，必须整包落盘 | 已知限制 |
| `/f/media/<hex>` URL 很长 | hex 长度 ≈ 2×URL 长度，设备 URL 上限未知 | 上机确认；别随意换编码方案 |
| 下载后大小 0 / 未落地 | `downloadFile` 返回路径不在预期层级或目录无权限 | `saveFrom` 用 `cachePathOf` 剥壳 + `wc -c` 校验 + `wget` 退路 |
| 桌面点击启动黑屏 | `manifest.json` 的 `props.addDesktop` 缺项 → `props=null` | 保持 `build.py` 的 `PROPS` 齐全 |

## 改动纪律

- 改 `index.js` 后必须跑 `_check_ui.py` 再 `build.py`；不用 `=>` / 模板串 / `let` / `const`。
- 改 `.amr` 必须同步 `cert`；编辑前先 `read`（文档可能被另一会话同时编辑）。
