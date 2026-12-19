---
name: randompic-dev
description: 在 LoliCVi 仓库里开发、改造、排障、验收随机图（randompic）miniapp 时使用，覆盖 7 个图源、巨型手写 render 的 UI 生成器流程、全屏触摸 v3、IME、保存链路与静态校验。
---

# 随机图（randompic）miniapp 开发

适用：`E:\A CODING\LoliCVi` 的 `projects/randompic`（自研随机图，appid `8001793430497120`，1.0.0）。先读本页，再查 `docs/接力开发交接文档.md` §十·八·五/六/七 与 §十·九 第 11–19 条。

## 1. 工程结构

| 路径 | 实测（2026-12-18） |
|---|---|
| `projects/randompic/app.js` | 88 行 / 2,201 B。`PageRes extends $falcon.Page` 管 on/off/trigger 与定时器 token；`App.onLaunch` 调 `setViewPort($falcon.env.screenWidth \|\| 1020)`；`meta.pages.index='pages/index/index.js'`；`isSingleJsBundle=false` |
| `projects/randompic/pages/index/index.js` | **3,109 行 / 124,028 B**，单页 SPA。顶部 `import bridge from 'bridge'`；`data: function()` 起，之后 `var style_0 = { '_': {`、`var render = function ()`、`var staticRenderFns = [];`。render 是 **20,759 B 的巨型手写 render** |
| `projects/randompic/build.py` | 141 行 / 5,276 B。`APPID='8001793430497120'` `VERSION='1.0.0'`；`MODULES`=`app.js.bin`+`index.js.bin`；`ADB=r'E:\A DL\adb.exe'` |
| `projects/randompic/qjsc20200705.exe` | 3,033,818 B，同目录有 `libgcc_s_dw2-1.dll`/`pthreadGC-3.dll` |
| `work/loli_ref/libjsapi_bridge.so` | **10,366,512 B**，md5 `bc04074d3363b39d8dfd26ac6cd8f503`，build 成 `libs/libjsapi_bridge.so` |
| `projects/randompic/randompic.1.0.0.amr` | **2,810,495 B**（`py -3` zlib-ng 留档），4 条目 |

`build.py`：`compile_module` 在源目录跑 `qjsc -m -M bridge -N qjsc_xxx -o <name>.c -c <name>`，抽 C 字节数组，**首字节必须 0x01**（否则报「设备要求 0x01！用的 qjsc 不对」），清 `*.js.bin.json`；`manifest={appName,version,appid,icon:'',quickjs,props,cert}`；`PROPS.addDesktop` 32 平台全 true（缺 props 从桌面点开会黑屏）；`cert` 为条目 `{size,md5}`；ZIP_DEFLATED 写 `manifest.json`+条目；`--install` push→uninstall→install→start。

## 2. 7 个图源（SOURCES）

| id | 端点 | 要点 |
|---|---|---|
| `lolicon` | `https://api.lolicon.app/setu/v2` | `tag`、`r18`(0/1/2)、`size`(默认 small)、`num=1`、`_rp=<ts>_<seq>`；解析 `obj.data[0].urls` 按 small/mini/thumb/regular/original 取档；meta=title·author·PID·tags |
| `bing` | `https://www.bing.com/HPImageArchive.aspx` | `format=js&idx=<0..7>&n=1&mkt=zh-CN&_t=`；`bingDay=today` 固定 0，否则随机并用 `bingSeen`（当天最多 8 个）避重；`images[0].url` 拼 `https://www.bing.com`，退路 `urlbase+'_1920x1080.jpg'`；meta 取 title/copyright/startdate |
| `search` | `SEARCH_EP`: `cn.bing.com/images/async?q=`、`image.so.com/j?q=`、`safebooru.org/index.php?page=dapi&s=post&q=index&tags=` | Bing 加 `&first=0&count=35&mmasync=1`；360 加 `&pn=0&rn=30`；booru 加 `&limit=20&pid=0&json=1`，都带 `_t`。Bing 解析 `<a class="iusc" m="{...}">` 的 `murl`/`turl`/`t`（另有按下标配对、裸扩展名退路）；360 取 `obj.data.list\|\|obj.list`；booru 取 `file_url`/`sample_url`/`preview_url`。`sView` grid=多选墙 / single=单张轮换 |
| `gif` | `otakugifs.xyz/gif?reaction=<type>`、`thecatapi.com/v1/images/search?limit=1&mime_types=gif`、Bing 搜索 | 10 种 reaction：hug/cuddle/kiss/pat/dance/happy/blush/cry/sleep/wink；Bing 走 `关键词 + ' gif'`，优先 `.gif`；猫猫取 `obj[0].url`；otaku 取 `obj.gif\|\|obj.url`。**实测：让 Bing 出 GIF 的是关键词里的 " gif"，`qft=+filterui:photo-animatedgif` 无效**（4 组样本 35/35） |
| `custom` | 用户填 `cUrl` | 必须 `http` 开头，`cBust=1` 加 `_t`；像图片直链就 `setImg`，否则 `httpGet`→`parsePageImgs`（`og:image`/`twitter:image`/`image_src`/`img` 的 `data-original`、`data-src`、`data-lazy-src`、`data-actualsrc`、`src`、`srcset`/CSS `background:url()`/裸图片 URL），去重后最多 20 个，`customNext` 轮换 || `direct` | `DIRECT_MAP` 8 个 | `pick`: xjh/paugram/alcy/dmoe/mtyqx/btstu-dm/btstu-moe/picsum。URL：`img.xjh.me/random_img.php?type=bg&ctype=acg&return=302`、`api.paugram.com/wallpaper/`、`t.alcy.cc/pc`、`www.dmoe.cc/random.php`、`api.mtyqx.cn/api/random.php`、`api.btstu.cn/sjbz/?lx=dongman\|moe`、`picsum.photos/1920/1080` |
| `yuki` | `https://pixiv.yuki.sh/api/recommend` | **必须带 `type=json`**（否则 302 回二进制，`JSON.parse` 必失败）；`size`+`proxy`(默认 `i.pixiv.re`)+`_rp`；响应在 **`data` 一层**：`obj.data\|\|obj`，`isAvailable===false` 判无效，`data.urls` 按 size 取档再回落 regular/original/small；meta=title·user.name·PID·tags；`proxyUrl` 对 `pixiv.yuki.sh` 原样放行（改写成 i.pixiv.re 会 404）。**UA 敏感：浏览器 UA 打 `/api/recommend` 得 403，`okhttp/3.12.0` 或不带 UA 才 200** |

`buildUrl` 里 yuki 默认 `size=regular`、lolicon 默认 `size=small`；`CFG_DEFAULT` 各源独立（storage）；所有源带 `_rp/_t` 防缓存，`reqSeq` 丢掉过期响应。

## 3. 结构约定与 UI 生成器（最重要的纪律）

`node work/_check_render.js` 实测：

```
data=91 computed=1 methods=104 style=122
render 引用成员 88 个，样式类 93 个
✅ 成员全部有定义   ✅ 样式类全部存在
```

- **UI 唯一真源是生成器**：`work/_ui_style.js`（275 行 / 16,629 B，`var style_0 = { '_': {` 开头）与 `work/_ui_render.js`（493 行 / 20,759 B，`var render = function () {` 开头）。
- `work/_patch_ui.py`（43 行）按三个锚点整块替换：`var style_0 = { '_': {`→`var render = function () {` 换 style；`var render = function () {`→`var staticRenderFns = [];` 换 render；再正则自检 `^    NAME: function` 与 `_vm.NAME(` 差集。
- 流程：**改生成器 → `& py -3 work\_patch_ui.py` → `node --check` → `node work\_check_render.js` → `build.py`**。**绝不直接手改 `index.js` 的 style/render 块**（下次 patch 全被覆盖）。
- `work/_patch_ui.py` 文件头是 GBK 乱码但能跑，别顺手"修编码"；`_check_render.js` 路径写死 `E:/A CODING/LoliCVi/...`，输出「未用到的 data 键 57 个」是信息项。
- **13 个样式键定义了但 render 没引用**（别当成已启用）：`imgNotice` `noticeLine` `stageImg` `settingsClose` `settingsCloseText` `btnMain` `helpBtn` `helpQ` `expandBar` `expandBtn` `expandText` `fsBtnOff` `galleryBtnOn`；`expandBar` 等 5 个是为参数面板折叠预留。

## 4. 关键行为与坑

### 4.1 保存链路（现行源码 ≠ 官方正解）

现行 `saveFrom`：`dir=this.saveDir`（默认 `ALBUM_DIR='/userdisk/Favorite/Pictures'`，`SAVE_DIRS=[ALBUM_DIR]`，另有 `SYS_PIC_DIR='/userdisk/Pictures'`；`toggleSaveDir` 现在只调 `openGallery()`）。调 `downloadFile({url, savePath:'/tmp/rp_dl_'+t0})`——**实测必须传 savePath**（否则 `error:3 "savePath is empty!"`），且它把 savePath 当**目录**，返回 `result=<savePath>/<hash>`。`handle` 取路径（`cachePathOf` 解多层包装）→`sizeOf(p)>0`→`finalize`：先 `rm -rf dst`，再 `shell('cp "src" "dst" 2>&1; echo RC=$?')`，`sizeOf(dst)>0` 才算成功（`[RP] SAVED <dst> size=<n> via=<how>`）。拿不到文件 → `fallbackCurl`：`shell('curl -k -sS -L --max-time 60 -o /tmp/rp_<t0>.jpg "url" 2>&1; echo RC=$?')`。`shell(cmd)=bridge.Shell.exec(cmd)`；**bridge 是模块不是全局**，漏首行 import 则 `shell()/sizeOf()` 恒 null/0，链路静默全废。保存后相册开着会 `scanGallery()`：扫 `ALBUM_DIR` 与 `SYS_PIC_DIR` 的 jpg/jpeg/JPG/png/webp，album 优先+文件名倒序，最多 120 张，`galleryBusy` 防重入。

**官方 2.15.6 正解（未移植，P2-3）**：`downloadFile(savePath)`→校验（非空 / 非 HTML-JSON / RIFF-WEBP 魔数 / 大小递增未超时）→`rename` 或 `copyFile`（原生 size 复核+fsync）→`md5Hex` 复核→报 `[RP] cp <ms>ms`。失败态：`no-path`、`empty-file`、`timeout-and-growing`、`html-or-json`、`fallback-no-path`、`no-copy-api`、`src-size-*`。**目录先探测 16 个候选**（`none`；`/userdisk/Pictures`、`Picture`、`picture`、`DCIM`、`DCIM/Camera`、`Camera`、`Photo`、`Photos`、`Picture/Screenshots`、`Screenshots`、`Shots`、`Favorite`、`favorite`、`FileShare/inbox`、`randompic/cache`；兜底 `/userdisk/randompic`），不是写死 `Favorite/Pictures`；写操作目标必须以 `/userdisk` 开头，否则 penguard 拒（`copyFile refused dst (not /userdisk)`）。

**早期实测（2026-11-14，v1.7.9 无 bridge）**：`globalThis.fs===undefined`、`require('fs')` 报 `could not load module filename 'fs'`；`$falcon.jsapi` 只有 `http.*`/`storage.*`；`downloadFile` 只落 LRU 缓存（`/userdata/miniapp/data/mini_app/cache/lru/<hash>`）并忽略 `path/dir/savePath`；JS 层无 shell。→ **"保存到相册受限"**：现包靠 bridge 的 `Shell.exec` 才有 cp 链路，真机是否进系统相册尚未逐项验证——**以 `[RP] SAVED`/`[RP] cp(...)`/size 日志为准**。

### 4.2 全屏触摸 v3（一滑就退出是旧病）

- `fsStage` 同时绑 `touchstart/touchmove/touchend` 与 `click: onFsStageClick`；**click 绝不能改回 `closeFullscreen`**。
- 关闭判定搬到 `touchend`：`onFsTouchEnd` 里 `!fsMoved && dur>0 && dur<700`（且收到过 touchstart）才 `closeFullscreen()`。
- 滑过（`>8px`）→`fsLastMove=now`、`fsSuppress=true`、`fsSupTimer=300ms` 复位；`onFsStageClick` 在 `fsSuppress || now-fsLastMove<900` 时吞迟到 click（`[RP] fs click swallowed late=`）。
- `fsSawTouch` 为真时 click 直接 return（touch 环境永不再关闭）；`fsOpenT` 开图后 500ms 内吞一切 click；无 touch 环境才退回 click 关闭兜底。
- 落点兜底：有的固件不派发 `touchmove`，`onFsTouchEnd` 用 `changedTouches[0]` 与 `fsStartX/Y` 比一次（`>8px` 也算滑动）；`fsStartSet` 守卫，没收到 touchstart 时不能拿 `(0,0)` 当起点。
- `openFullscreen` 复位 `fsScale/fsX/fsY/fsDrag/fsSuppress/fsMoved/fsLastMove/fsStartSet/fsOpenT`，关闭时清 `fsSupTimer`；`clampFs` 1..8、±0.5、`animateFs` 8 步×16ms，`translate() scale()`+`transform-origin: center center`。
- 离线回归 `node work/_test_fs_logic.js` 抽全屏方法块跑 12 个场景：必须 **ALL PASS**。

### 4.3 IME（本设备没有 `$npage.startTextEdit`）

走 native `global` 模块：`new Global().startTextEdit(JSON.stringify({...})) -> uuid`，结果从 **`textEditFinished` 事件**回调 `(uuid,jsonData)`，`jsonData` 有 `editConfirmed`/`text`；看完 `closeTextEdit(uuid)`。`ensureGM(cb)`：同步 `getGMSync()`（`require('global')`→裸 `globalModule`→`globalThis`），失败再 `import('global')`，1.8s 超时回落；`gmFromModule` 取 `m.default||m`，先 `new c.Global()` 再退 `c.startTextEdit`。`imeRegister(gm)` 返回 `this._imeOn` 或 `null`；`editField` 里无 `startTextEdit` 或 register 为 null 时**直接转 `editFieldLegacy` 并 return**（否则 `editingKey` 卡死）。`beforeDestroy` 里 `textEditFinished.off(this._imeOn)`。确认回调：浅拷贝 `curCfg` 写入→`cfgMap`→`persist()`。

### 4.4 Vue 2 / 日志 / 协议

- **Vue 2 侦测不到 `obj[key]=v` 新增属性**：改配置一律浅拷贝换对象（`Object.assign({},curCfg)`）；`searchSel` 同理。
- **`console.log` 不落盘**（loglevel=0），只有 `console.warn/error` 进 `/userdata/applog/YD_PEN_APP.log`；调试用 `console.warn('[RP] ...')`。
- 用户真机确认：`image` 三种本地协议都能用，稳定性 **`file > data ≈ base64`**；跨境可达（safebooru/360）；6 个标签页 170×560 不挤（yuki 复活后 7 个待确认）。

## 5. 验证与构建（按顺序）

```powershell
$node = "C:\Users\34784\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe"
& $node --check projects\randompic\pages\index\index.js   # exit 0
& $node work\_check_render.js                             # data=91 computed=1 methods=104 style=122
& $node work\_test_fs_logic.js                            # 12 场景 ALL PASS
cd projects\randompic
& py -3 build.py                                          # randompic.1.0.0.amr 2,810,495 B
cd ..\..
& py -3 work\_verify_gallery_amr.py
```

`_verify_gallery_amr.py`（28 行）输出 4 条目、manifest 7 键、`props.addDesktop` 32 平台、cert 三项 size、`index.js.bin` 首字节 `0x1`、`CERT MATCH app/idx: True`；并查源码含 `ALBUM_DIR` 等相册符号与三种 scheme、不含 `armGalleryTimer/galleryTimer/GALLERYPROBE/SAVEPROBE`。

**验收只认四条目（大小+md5+cert）**：

| 条目 | 大小 | md5 |
|---|---|---|
| `manifest.json` | 1,468 | `d6213a1c513810ba072c31db28889bc6` |
| `app.js.bin` | 2,328 | `38a001d8e6fc5d5a326af842c63a9f9c` |
| `index.js.bin` | 71,817 | `963199c053a3ae296cd56d0e7f2a4142` |
| `libs/libjsapi_bridge.so` | 10,366,512 | `bc04074d3363b39d8dfd26ac6cd8f503` |

- **不认整包字节数、不认整包 md5**：同源码 `py -3`(3.15.2 zlib-ng) 得 2,810,495 B，自带 3.12(zlib 1.3.2) 得 2,730,181 B，差 ~80KB 且都合法；ZIP 时间戳每次不同。
- 数行数用 `-Encoding utf8` 或 Python（PS 5.1 默认 GB2312 少报）；`index.js` 实际 3,109 行。构建必须 `& py -3`；`node` 可能不在 PATH（本次实测用 DSH runtime 自带 v24.21.0）。`app.js.bin`/`index.js.bin` 是 build 产物不是源码。

## 6. 上机与调试

```bash
adb push projects/randompic/randompic.1.0.0.amr /tmp/deploy.amr
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli uninstall 8001793430497120"
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/deploy.amr"
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli start 8001793430497120"
```

- `start` 的 `<appid> <page>` 不要带 `--`；**应用已运行时 start 不重载，必须 uninstall→install**。
- 清日志 `adb shell ": > /userdata/applog/YD_PEN_APP.log"`，**别删文件**；看 `adb logcat -s miniapp | findstr "[RP]"`。
- 息屏中断测试：`echo 0 > /sys/devices/platform/a088000.cvifb/graphics/fb0/blank`。
- 抓屏用 `captureFB`（`miniapp_cli capture` 拍的是桌面/空白）；整帧按 **170×560、stride 688** 解析。

**待办**：**P0-E 逐源上机**（Bing 每日日期版权；搜索三站 grid/single；动图三源 GIF；自定义直链；直出 8 上游；yuki 三档；全屏滑动不退出；IME）；**P0-F** 滑动不退出/轻点<700ms 退出/长按 1.5s 不退出/IME 确认回填+persist/取消清 `editingKey`，看 `[RP] fs touch end moved=/dur=`；**P0-G** 白底顶栏+18px 标题、7 个 40px+2px 下划线标签是否挤、右栏 240px+左 flex:1、`metaRow`/`waitWrap`、`fsStatusText`。**未实现**：`selfCheck`/`diag`/在线更新（只命中 `updateFsText`）、penguard 替代 bridge、保存正解链路、16 候选目录探测。

## 7. 2.15.6 官方逆向结论（`docs/随机图片2.15.6逆向分析.md`）

官方包 1,345,155 B / 90 条目，appid `8001793430496591`，`app.js.bin` 131,816 B、1,858 atom、64 方法、84 data 键。**2.15.6 是"换底座"**：

| 项 | 我们 1.0.0 | 官方 2.15.6 |
|---|---|---|
| 原生模块 | `libjsapi_bridge.so` 10,366,512 B | `libjsapi_penguard.so` **28,772 B**（md5 `7cf11c9675d8ace1593d7e9207960cab`） |
| 注册名/API | bridge（Shell/Video/Audio/Files/Fetch/RimeIme/Dbase） | `require('penguard')`，**16 个导出**：probe/statPath/listDir/makeDirs/copyFile/removePath/readText/writeText/run/chmodPath/md5Hex/freeSpace/runDetached/srvAlive/srvStop/readAt（实际用 makeDirs/copyFile/statPath/md5Hex/runDetached） |
| 本地图 scheme | file→data→base64 都支持 | **只用 `file://`**（无 `base64://`、无 `data:`） |
| 保存 | shell cp + wc 校验（未上机逐项） | `downloadFile(savePath)`→`copyFile`（size 复核+fsync）→`md5Hex` 复核 |
| 包体 | 4 条目 / 2.80 MB | 90 条目 / 1.35 MB（87 个 `libs/*.so` 占 94.1%，实为 4 份实体：arm 28,772 / arm64 38,016 / arm-y09 22,840 / arm64-y09 37,952） |

- penguard 沙箱写死在原生层：`makeDirs`/`copyFile` 目标必须以 `/userdisk` 开头；`md5Hex` 走 `/usr/bin/md5sum` 并校验 rc。官方架构同路（单 `app.js`+原生模块+CSS transform 缩放+`file://`），照行为面重写即可。
- **功能面差距 5 块**：①搜索（Bing/360/二次元+多图/单图）②GIF（3 站×反应+关键词）③批量保存④在线更新（`http://118.178.110.79:8443/api/updates/8001793430496591/latest.json`，`runDetached` 起 `miniapp_cli install`）⑤自检 `selfCheck`/`detectP5`+64KB 日志上报（`POST /api/logs`）。**①②③ 12-12 已写进源码，④⑤ 未做**。
- 包体瘦身（P2-7）：去 10.3MB bridge 换 28KB penguard，2.80MB→~40KB，代价要有 16 API 原生实现并上机验证。

## 8. 坑速查表

| 现象 | 根因 | 处置 |
|---|---|---|
| 整包大小/md5 对不上 | zlib 实现不同、ZIP 时间戳 | 只比条目 size+md5+cert |
| 桌面点击黑屏 | manifest 缺 `props`，`miniapp_cli start` 却正常 | PROPS 已补 32 平台；等守护进程刷新 `packages.json` |
| 改了代码没生效 | start 不重载；或手改 style/render 被 patch 覆盖 | uninstall→install；只改生成器 |
| 保存静默失败 | 漏 `import bridge`（非全局） | 首行 import；看 `[RP] dl ret`/`cache=`/`cp(...)` |
| `savePath is empty!` | 实测必须传 savePath 且当目录用 | 传 `/tmp/rp_dl_<t0>` 再 cp |
| 一滑就退出预览 | click 绑回 `closeFullscreen`/合成 click 晚于复位 | v3：吞迟到 click、touchend 判轻点、`fsOpenT` 保护 |
| 点输入框无反应 | 用了不存在的 `$npage.startTextEdit` | `ensureGM` 走 global 模块+`textEditFinished` |
| 改配置界面不刷新 | Vue 2 侦测不到新增属性 | 浅拷贝换对象 |
| yuki 解析失败 | 没带 `type=json` 或读 `obj.urls`（应在 `obj.data.urls`）；同站代理被改成 i.pixiv.re | 固定 type=json；读 `obj.data\|\|obj`；放行 `pixiv.yuki.sh` |
| yuki 403 | `pixiv.yuki.sh` 按 UA 拒客 | 用 `okhttp/3.12.0` 或不带 UA |
| Bing 出不了 GIF | `qft=filterui:photo-animatedgif` 无效 | 关键词里带 ` gif` |
| 行数少报 | PS 5.1 默认 GB2312 | `-Encoding utf8` 或 Python |
| 日志看不到 | `console.log` 不落盘 | 一律 `console.warn('[RP] ...')` |
| 相册换方式顺序错 | 只改了一处 | `gallerySchemeName` 与 `applyGalleryStage` 的 `stage===1` 同步，`file→data→base64` |
| `install failed: 2` | 改包不修 cert | 用 build.py 生成 |
