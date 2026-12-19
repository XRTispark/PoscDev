# omorashi.org 词典笔客户端（omorashi.1.0.0.amr）

设备：有道词典笔 S6P（CVI cv182x / ARMv7 / Buildroot 2021.05，**不是 Android**）。
应用：QuickJS 小程序（`.amr`），单页 SPA，全部业务逻辑在 `pages/index/index.js`。

## 一、总体结构

```
电脑（Windows）                     词典笔
┌──────────────────────────┐        ┌──────────────────────────┐
│ tools/omor_relay/relay.py│◀──HTTP─│ omorashi.1.0.0.amr       │
│   :3080                  │        │  pages/index/index.js    │
│   ├ cookies.py  过 CF    │        │  bridge.Shell / Files    │
│   ├ fetch.py    取页面   │        │  http.downloadFile       │
│   └ parse.py    IPS→JSON │        │  openSystemVideo         │
└──────────────────────────┘        └──────────────────────────┘
        │ HTTPS + cf_clearance
        ▼
  www.omorashi.org（IPS 4.x，整站在 Cloudflare 之后）
```

为什么必须有中转：站点在 Cloudflare managed challenge 后面，纯 HTTP 库与 headless
浏览器一律 403；只有**有头 Edge + 独立 profile** 能过挑战拿到 `cf_clearance`，
而该 cookie 绑 IP/UA/指纹并会过期。设备既跑不了 Edge 也存不住这套状态，所以把
「过 CF」这一件事固定在电脑上。

## 二、启动

```powershell
cd tools\omor_relay
py -3 relay.py --port 3080            # 首次会自动起 Edge 过挑战
py -3 relay.py --port 3080 --no-preflight   # 跳过启动自检（cf 有时慢）
py -3 cookies.py --force              # cf_clearance 过期时手动重刷
```

Windows 也可直接双击 `tools\omor_relay\start_relay.cmd`
（自动选 `py -3`/`python`、缺 `websocket-client` 会自动 `pip install`）。
**`relay.py` 不是单文件**：必须和 `cookies.py` / `fetch.py` / `parse.py`
放在同一目录一起运行，单独拷走会报 `No module named 'cookies'`。
可直接下载打包好的 [releases/tools/omor_relay_windows.zip](releases/tools/omor_relay_windows.zip)
解压后运行 `start_relay.cmd`。

客户端默认指向 `http://192.168.101.31:3080`（`index.js` 里的 `DEFAULT_RELAY`），
可在应用「设置」页改。relay 只监听局域网并做 IP 白名单，非 127/局域网来源直接拒绝。

## 三、relay 接口

浏览器/设备侧（返回 JSON，错误一律 `HTTP 200 + {ok:false,error,message}`）：

| 端点 | 说明 |
| --- | --- |
| `/api/health` | `ok/cfOk/loggedIn/user/version` |
| `/api/forums` | 分区 → 板块树 |
| `/api/forum?id=&slug=&page=` | 板块话题列表 |
| `/api/topic?id=&slug=&page=` | 话题正文（posts / images / videos） |
| `/api/search?q=&type=forums_topic&page=` | 搜索，**`type` 必填**，缺了会「解析失败」 |
| `/api/img?u=<url>` | 代理图片（**显示**用，jsapi http 不丢 query） |
| `/api/media?u=<url>` | 代理视频，支持 `Range` |
| `/api/attach?id=&key=&name=` | 登录附件 |
| `/api/login` `/api/logout` `/api/refresh` | 会话维护 |
| `/api/page?u=<url>` | 通用页面代理 |

**下载/播放专用路径式端点**（关键，见下节）：

| 端点 | 说明 |
| --- | --- |
| `/f/img/<hex(url)>` | 图片，参数编进路径 |
| `/f/media/<hex(url)>` | 视频，支持 `Range` / 206 |
| `/f/attach/<id>/<hex(key)>/<name>` | 附件，需登录 |

`hex()` = URL 的 UTF-8 字节小写十六进制；服务端 `unhex()` 校验长度与 UTF-8，
非法返回 400。

## 四、三条硬约束（都是踩出来的，禁止回退）

1. **`downloadFile` 会丢掉 URL 的 query。** 实测网关收到的是空参数。
   因此凡是交给设备下载器的地址一律用 `/f/...` 路径式端点；
   `/api/img?u=` 只用于**显示**（jsapi http 不丢 query）。`_check_ui.py` 有闸门守着。

2. **`bridge` 是模块不是全局。** `globalThis.bridge === undefined`，
   必须 `import bridge from 'bridge';`。缺这行会让 `shell()` 恒 `null`、
   `sizeOf()` 恒 `0`，保存链路整体失效且不报错。

3. **设备没有 Android 工具链。** 无 `am`、无 `curl`（只有 busybox `wget`）。
   打开视频的唯一入口是 `bridge.Shell.openSystemVideo(path)`，**吃本地路径不吃 URL**；
   所以播放流程是「先落盘 → 再交给系统播放器」。末路才是
   `$falcon.navTo('falcon://8001661999525016/index', {})` 跳自带「视频播放器」。

## 五、保存链路

```
downloadFile({url:'<relay>/f/img/<hex>'})
   → 返回 LRU 缓存路径（savePath 传了也被忽略）
   → cp 到 /userdisk/Favorite/Pictures 或 /userdisk/Favorite/Videos
   → wc -c 校验大小，>0 才算成功，toast 报 KB
失败 → wget -q --no-check-certificate -T 120 -O /tmp/... （唯一退路）
```

`downloadFile` 不可用时直接走 `wget`，`via=` 日志区分。

## 六、构建与安装

```powershell
cd projects\omorashi
py -3 build.py                        # qjsc 编译 + 打包 omorashi.1.0.0.amr
py -3 build.py --release              # 正式包：校验后复制到 releases\apps\
py -3 build.py --install              # 再 push/install/start 到真机（adb）
py -3 build.py --release --install    # 出正式包并装到真机
build-release.cmd                     # Windows 一键出 release（可加 --install）
```

Linux 同一条命令也能跑（自动选仓库 `vendor/` 下的 Linux 版 qjsc；
可用环境变量 `QJSC` / `BRIDGE_SO` / `ADB` 覆盖，bridge 默认取
`work/loli_ref/libjsapi_bridge.so`）。`build.py` 每次构建都会自检：
cert 的 size/md5 与实际字节一致、`.js.bin` 首字节 `0x01`、
包内 bridge 是 32 位 ARM ELF 且含 `openSystemVideo`/`downloadFile`、
`props.addDesktop` 完整；缺 bridge 直接报错不出包。

Release 产物：`releases/apps/omorashi.1.0.0.amr`（2,717,721 B，
md5 `0d2b6eae6d390c0bfcae6b30d0dc6e74`，
sha256 `069bff11dcefdecf13a7aff2dc9f8ed072b9346c91eb9d341e0554364698c8ef`）。已在 S6 Pro VM 上验证
`miniapp_cli install/start` 返回 `ret:0` 并能正常出首页；
真机 S6P 上用 `--install` 或 `adb push` 安装，运行时需 PC 侧先起
`tools/omor_relay/relay.py`（默认中转 `http://192.168.101.31:3080`）。

构建细节：`qjsc20200705.exe -m -M bridge -N <cname> -o x.c -c <name>`，
从 C 里提 `const uint8_t[]` 字节，**首字节必须是 `0x01`**（字节码版本），
然后 zip 成「manifest.json + *.js.bin」。`manifest.json` 的 `props.addDesktop`
必须齐全，缺了会 `props=null`，从桌面点击启动黑屏。

装包：`adb push` → `/usr/bin/miniapp_cli uninstall/install/start`，
需 `LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs`。

## 七、界面

单页状态机，`view` ∈ `home / forum / topic / viewer / settings / search / player / probe`。
视口固定 1020 逻辑宽（`$falcon.env.screenWidth` 兜底 1020）。

- **home**：板块树
- **forum**：话题列表 + 翻页
- **topic**：楼层，图片网格、视频行
- **viewer**：全屏看图，`translate()+scale()` 挂在包裹 div 上（直接给 image 传 style 不生效），支持双指缩放/拖动/左右切换
- **search**：输入走系统输入法
- **settings**：relay 地址、登录、清缓存
- **player**：下载进度与播放状态
- **probe**：设备能力自检（bridge 模块表、http.request、openSystemVideo 等）

**输入法**：设备没有可用的 `input` 标签，必须
`gm.startTextEdit(JSON.stringify({...}))` + `gm.textEditFinished` 回填。
`$npage.startTextEdit` 在本机不存在。

**点击不冒泡**：容器与 text 子元素都要绑 click，否则点文字无反应。

## 八、自检

```powershell
py -3 tools\omor_relay\test_parse.py                       # 解析单测
cd projects\omorashi; py -3 ..\..\tools\omor_relay\_check_ui.py   # 静态闸门
```

`_check_ui.py` 检查：style 类名是否都有定义、是否混入 ES6 语法
（`=>` / 模板串 / `let` / `const`）、`_vm.x` 是否有未定义引用，
以及第四节三条硬约束（`import bridge`、无 `am start`、无 `curl`、
下载链路必须是 `/f/` 路径式端点、`openSystemVideo` 传本地路径）。

## 九、已知限制

- 游客只能看 `/uploads/` 公开媒体；`attachment.php` 附件需登录，
  未登录时 `/f/attach` 返回 `login_required`。
- `cf_clearance` 会过期（换 IP、改 UA、久置），表现为全站 403，
  重跑 `py -3 cookies.py --force` 即可。
- 站内 HTML 懒加载：图片真实地址在 `data-src`，视频在 `data-video-src` / `<video>`。
- 播放前必须先整包落盘（`openSystemVideo` 不吃 URL），大视频会有等待。
- 云端 VM 是 S6 Pro（640×260，逻辑视口 1020×414），比 S6P（真机）小；
  能在 VM 上跑通的布局在真机上应更宽松。

## 十、本轮修复（云端 dictpen-vm 实测）

在 S6 Pro VM（`1536M / 2 vCPU`，TCG 很慢，渲染一页十几秒）上用
`tools/omor_relay/mock_relay.py` 起的模拟中转跑通了整条链路，同时修掉 5 个阻断性问题：

1. **页面模块里没有 `BasePage`**：QuickJS `-m` 每个文件独立作用域，
   `pages/index/index.js` 引用 app.js 的 `BasePage` 直接 `ReferenceError`，
   页面根本挂不上。已在 index.js 顶部内联 `PageRes/BasePage`，并在 app.js
   补 `$falcon.useDefaultBasePageClass(BasePage)`。
2. **`tapBlock` 子节点嵌套数组丢内容**：`_c('div', ..., [childFn()])` 在设备渲染器里
   整棵子树不渲染（首页卡片/论坛行/输入框全是空壳）。改成扁平传递 `kids`。
3. **`tapBlock` 内部 text 没绑 click**：设备点击不冒泡，点卡片文字无反应。
   新增 `bindTap()` 递归给子节点补 `data.on.click`。
4. **页面内容不能滚动**：div 不会滚动，且 `scroller` 不吃 `flex: 1`。
   主体改为 `<scroller>` + `height: '100%'`，内容包一层 `scrollInner`。
5. **root 动态子节点无 key**：跨视图增删子节点时框架错配节点，
   forum/topic 的 pager 被拉成半屏高（body 只剩 180 逻辑高）。
   给 root 的 topbar/banner/toast/body/searchPager/pager 都加了 `key`。
6. 另外修了帖子缩略图取错值（`mm.thumb` 其中 `mm` 是下标），缩略图此前 src 为空。

已实测通过：首页 → 板块列表/翻页 → 话题列表 → 话题内容滚动 → 缩略图 →
全屏查看器（翻页、缩放 150%、保存 `/userdisk/Favorite/Pictures/om_*.jpg`）→
视频下载落盘并 `openSystemVideo`（返回 `{ok,url,port}`）。

### VM 联调方法

```sh
python3 tools/omor_relay/mock_relay.py --port 3080        # 模拟中转（无外网/CF 时）
# 构建时把 DEFAULT_RELAY 暂改为 http://10.0.2.2:3080（SLIRP 网关）
python3 tools/device/vm_swipe.py 320 150 320 45 16        # QMP 注入慢速滑动（VM 无触屏注入命令）
```

- 模拟中转覆盖 `health/forums/forum/topic/search/login/img/media/attach`，
  日志在 `/tmp/mock_relay.log`；样片可放 `/tmp/demo.mp4`。
- VM 上的日志不要 `: >` 截断（miniapp.real 持着 fd 会丢日志），直接 grep 追加内容。
- 输入法（`gm.startTextEdit`）在 S6 Pro VM 上点输入框没有弹出键盘，搜索/登录/改 relay
  的**文字输入**还没在 VM 上验证，需要在 S6P 真机确认。

## 十一、登录失败修复

现象：设备端只弹「登录失败：fetch_error」，relay 日志里 `POST /api/login` 是 200。
根因与修复：

1. **登录表单字段不全**：IPS4 登录必须带 `_processLogin=usernamepassword` 和登录页里的
   `ref`，此前漏了，站点当普通表单提交、不建立会话。`fetch.login` 已补齐。
2. **302 下发的登录 cookie 没收**：`ips4_member_id` / `ips4_login_key` 在 302 响应头里，
   旧实现用无 `CookieJar` 的 opener 跟随跳转，最终拿不到。改为 `http.cookiejar.CookieJar`
   带缓存的非登录 cookie 发请求、自动收 `Set-Cookie`，成功后再 `cookies.set_login` 落盘。
   seed 时排除 `LOGIN_COOKIES`，避免输错密码仍沿用旧会话误判登录成功。
3. **错误原因被吞**：`relay._fail` 只回 `error`/`detail`，客户端只读 `o.detail || o.error`，
   于是任何失败都显示 `fetch_error`。现在 `_fail` 同时回 `message`+`detail`，客户端优先显示
   `detail || message || error`；`fetch.login` 区分出 `LoginFailed`（账号密码错 / 无 cookie）、
   `FetchTimeout`、网络错误、缺 `csrfKey` 等情况。
4. `parse.parse_csrf` 增加隐藏域 `name="csrfKey" value="..."` 写法匹配（之前只匹配 JS 变量）。
5. `relay.py`/`cookies.py` 缺依赖或同目录模块时给出可操作的中文提示；新增 `start_relay.cmd`
   与 `README.txt`，`releases/tools/omor_relay_windows.zip` 包含完整 4 个 py 文件。

6. **设备 POST 发不出 body（新发现）**：VM 抓包确认 `$falcon.jsapi.http.request` 的
   `POST` 实际发成 `Content-Length: 0`、`application/x-www-form-urlencoded`，`data` 和
   `headers` 都被忽略——所以即使 relay 修好，登录也收不到账号密码。现改为登录/登出走
   `GET /api/login?auth=...&password=...`、`GET /api/logout`；relay 同时保留 POST 兼容。

自测：假 IPS4 服务器覆盖「正确密码 / 错误密码 / 缺 csrf」三条路径均通过；
VM + 真实站点 HTML 样本（`work/omor_probe/*.html`，由真实 `parse.py` 解析）跑通：
首页 → 板块 25 条话题 → 视频帖（18 篇回复/12 个视频，下载到 `/userdisk/Favorite/Videos`
并调用 `openSystemVideo` 成功）→ 图片帖（25 篇/28 张图，缩略图解码显示、全屏查看器加载原图）。
真实站点的登录需在 Windows 本机 relay 上验证（云环境无 Edge/CF cookie）。

## 十二、VM 联调中的两个关键修复

1. **「本页暂无话题」/ 请求静默丢失**：旧 `loadForums/loadForum/loadTopic/doSearch` 都有
   `if (this.busy) return;`，前一个请求（如登录/刷新）未回调或卡住时会静默吞掉后续请求，
   页面就停在空列表。现改为各自维护请求序号（只采纳最新响应），不再阻止加载；加载失败时
   显示错误并提供「重新加载本页」。
2. **emoji / 符号导致渲染线程卡死→ANR**：真实帖子/标题含非 BMP emoji（💛💦👍😁）以及
   BMP 符号（⭐ U+2B50、✨ U+2728、❤ U+2764），设备文本渲染器会卡死主线程 30s+ 被看门狗
   杀掉（日志 `Blocked in handler on Main` / `Kill self after 1 second due to ANR`），表现为
   页面停在「加载中…」或空白。现 `safeStr/tx/直接文本` 统一经 `cleanText` 过滤代理对、
   变体选择符和符号区（U+2300–23FF / U+2600–27BF / U+2B00–2BFF）；VM 上真实 25 帖图文
   页面不再 ANR。
