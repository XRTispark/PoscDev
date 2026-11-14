# 笔上DSH miniapp 分析（设备实机版）

> 分析对象：词典笔上已安装的「笔上DSH」小程序
> 采样方式：`adb pull` 从设备取出（2026-11-14），原文落在 `work/dsh-miniapp-device/`
> 参考源码：`work/dsh-miniapp-device/app.js`（1811 行，纯文本 JS，非字节码）

## 1. 身份与包结构

| 项 | 值 |
| --- | --- |
| appid | `8001891010070002` |
| appName | 笔上DSH（manifest 里是 UTF-8：`e7 ac 94 e4 b8 8a 44 53 48`；adb 直出中文会显示成 GBK 乱码） |
| version | 1.1.2（源码 `var VER = '1.1.2'`，头部注释却写 `v0.1.0`，注释未同步） |
| 安装位置 | `/userdisk/secondary/miniapp/data/mini_app/pkg/8001891010070002/` |
| quickjs | `20200705`, `bigNum:false` |
| 打包 | `single-js-bundle: true` —— 全应用只有 1 个 `app.js` |
| cert | 仅 `app.js` {size 75957, md5 `589676adfb529b2c5210a28ba279ffd8`} |
| 目录 | `a/` = app.js(75957) + ios_icon.png(7535) + manifest.json(310)；`data/` 为空 |

同机共装 75 个小程序；这是唯一一个和 PC 上 DeepSeek Harness 联动的。

**关键点：`app.js` 是明文 ES5 源码，不是 `*.js.bin` 字节码。** 文件头是 `/* ====...` 注释，
与本工程 `releases/` 里那些 QuickJS 字节码包不同。也就是说它是**手写/手工内联**的：
直接把 Vue 2 编译后的 `render(_c)` 函数写进单文件，标 `_compiled:true`、`staticRenderFns:[]`、
`_scopeId:'data-v-00d1n002'`，再手工装配 falcon App（见 §5）。源码注释自称「dino 同款结构」，
说明作者照搬了设备上另一个 dino 小程序的装配套路。

## 2. 它是什么

一个**跑在词典笔上的 DSH 远程客户端**：把 PC 上 DeepSeek Harness Web（监听 `:3080`，
需装 `pen-gateway` 插件提供 `/api/pen/*`）的会话、消息、模型、生成状态搬到 960×266 横屏小屏上。
笔本身不跑模型，只做「显示器 + 输入板 + 轮询/长轮询客户端」，所有推理在 PC 侧发生。

- 默认服务器写死 `var DEFAULT_SERVER = 'http://192.168.1.119:3080'`（app.js:23）。
- 全部请求走 **GET**（注释：原生 http 的 POST body 未验证，app.js:11）。
- 断网时退化成只读缓存（显示上次会话列表/消息快照）。

## 3. 与 PC 的通信协议（pen-gateway）

`penGet(path, cb)`（app.js:347）统一封装：
`$falcon.jsapi.http.request({url, method:'GET', headers:['Accept:application/json'], timeout:12})`
+ 15s 看门狗 + 手写 UTF-8 解码 `bytesToStr`（因返回可能是 byte 数组而非 string）。

| 端点 | 用途 | 调用处 |
| --- | --- | --- |
| `/api/pen/sessions` | 会话列表（过滤 `blank`） | loadSessions:649 |
| `/api/pen/tail?sessionId=&n=` | 尾部 N 条 + running + ctx | loadFirstPage:732 / 兜底:1006 |
| `/api/pen/prompt?sessionId=&text=` | 发消息（queue 模式） | send:1421 |
| `/api/pen/new` | 新建会话（注释写 `?cwd=` 但代码未带） | newChat:1441 |
| `/api/pen/cancel?sessionId=` | 停止当前轮 | cancelRun:1433 |
| `/api/pen/health` | 探活（头部注释列出） | — |
| `/api/pen/models?sessionId=` | 模型列表 + current | openChat:717 / openModel:1495 |
| `/api/pen/setmodel?sessionId=&provider=&model=` | 切模型 | tapModel:1508 |
| `/api/pen/watch?sessionId=&since=&timeout=12` | 长轮询增量 | startWatch:917 |
| `/api/pen/before?sessionId=...` | 向上翻页取更早消息 | loadOlder:893（不可用时退 tail） |
| `/api/pen/s/<id>` | **路径式**完整会话快照 | snapUrl:981 |
| `/api/pen/h/<hex>` | **路径式**配置回显（文本 hex 编码进路径） | cfgUrl:985 |
| `/api/pen/cfg?text=` / `/api/pen/snapshot` | 头部注释列的旧接口 | 代码实际已换成上面的 /h/ /s/ |

**为什么有 `/s/<id>` 和 `/h/<hex>` 这种路径式接口**（app.js:979 注释原文）：
> 「缓存用的取数 URL：必须是**无 query** 的路径式接口（downloadFile 会把 ?a=b 丢掉，实测网关收到的是空参数）」

即：笔运行时 **fs 没有 writeFile**（注释 app.js:39-42），「写文件」唯一办法是让网关把内容回显成一个
URL，再用 `$falcon.jsapi.http.downloadFile({url, savePath})` 落盘；而 `savePath` 被当**目录**，
内容落成 `<savePath>/<url哈希>`。因为 downloadFile 会丢 query，所以正文必须编码进 URL 路径。

### 实时性：两套机制 + 自动降级
- `startWatch()`：长轮询 `/watch`，成功后 300ms 再挂；`res.changed` 才合并尾部 5 条。
- 失败 3 次 → `_noWatch=true`，改 3s 轮询 `/tail?n=5`（app.js:944-946）。
- `pollLoop()`：另有 2.5s 一次的 `pollOnce()`，走 `/s/<id>` 下载完整快照落盘再读回渲染；
  网关无 `/s/` 时退内存 `/tail?n=200`（`memFallback`），保证界面永远能刷出来。
- `send()` 乐观插入用户消息，真实状态靠轮询收敛（app.js:1415）。

## 4. 页面与交互（单组件状态机）

`page` 五个取值：`list | chat | plug | model | setup`（app.js:498）。整个 UI 是**一个组件**
`DshPen`，靠 `view()`（:1204）按 page 生成 `blocks[]`，`render()`（:1531）把块翻成
`div`/`text`/`scroller` 节点。

`view()` 把内容抽象成 4 类块：
- `row` 列表行（会话/模型/插件，带 `running` 高亮）—— 点按触发 `tap`
- `bubble` 左右气泡（`me` 决定左/右），自己算折行，每行一个 `<text>`
- `more` 「↑ 加载更早的对话」/ `bar` 进度条 / `sys` 提示与错误

布局固定：顶栏 `HEAD_H=34` + 底栏 `FOOT_H=38` → 正文 `BODY_H=194`（266-34-38）。
排版常量（app.js:485-490）：`FS=22`、`LINE_H=27`、`WRAP_COLS=26`（约 570px）、
气泡宽度按 `W_STEP=20` 量化到 `W_MIN=100..W_MAX=560` 的**静态 class**（不碰动态 style）。

交互分工（app.js:1266-1295，`tapHeadLeft/Right`、`tapFootLeft/Right`）：
- 顶栏左：chat→返回列表；list→插件页
- 顶栏右：chat→选模型；list/setup→改服务器地址
- 底栏左：chat→输入框；list→新对话
- 底栏右：setup→用默认地址；list→插件页；chat→回到底部

**渲染护栏**（防止节点过多拖垮 QuickJS，app.js:1117/1138）：
- 超长会话只画最近 **40** 条（200 条≈1400 个 text 节点会把运行时拖死）
- 单条最多 **80** 行（≈2000 字），再多折叠并加 ` …`

**输入**：优先系统 IME（`new globalModule.Global()` → `startTextEdit` / `textEditFinished`，
支持中文、`inputType:'ZhCNPreferred'`）；IME 不可用时回退自带屏幕键盘 `KB_ROWS`（:430，
QWERTY + 删除/收起/发送）。`startIme`/`imeOnEditFinished`/`closeIme` 在 app.js:270-322。

**插件系统**（app.js:378-427）：`globalThis.__DSHPEN.register({id,name,desc,commands,transform})`，
状态存 storage 键 `dshpen_plug_on`。两个内置插件：
- `quick-commands`（:1728）：4 条快捷指令芯片「继续任务 / 总结 / 报错分析 / 笔端适配」
- `text-slim`（:1740）：显示前剥 markdown（``` → 〔代码〕、去 `**`/`#`/`` ` ``/链接）

插件页 `plug` 可逐条开关；`commands` 最多取 5 条，`transform` 串行作用于每条消息文本。

**storage 两段式探测**（app.js:240-260）：先试位置参数 `getStorage(key)`，失败再试对象参数
`getStorage({key})`，把结果记为 `STORAGE_MODE='pos'|'obj'`，之后统一走 `storageGet/Set`。
这是为了兼容不同设备/版本 jsapi 的签名差异（与本工程「模块名/ABI 差异」是同一类问题）。

## 5. 装配方式（对逆向工程最有价值）

不用 `.vue`、不用打包器、不走 `__loadModuleDefault` 的动态 import 文件：

```js
var script = { name:'index', data:DshPen.data, mounted:DshPen.mounted,
  methods:DshPen.methods, render:DshPen.render, _compiled:true,
  _scopeId:'data-v-00d1n002', style: style_0['_'] };   // app.js:1758
class BasePage extends $falcon.Page {}
class App extends $falcon.App {
  onLaunch(o){ super.onLaunch(o); this.setViewPort(960);
               $falcon.useDefaultBasePageClass(BasePage); }
}
$falcon.__AppClazz = App;
$falcon.__loadModuleDefault = async function (fileName) { ... };
App.__pages = {}; App.__pages['index'] = _exports;        // app.js:1794-1800
```

`globalThis.__DSHPEN_UI`（:1803）把 DshPen / plugins / cache 暴露出来，注明「供 node 侧测试
（生产无副作用）」——说明作者是在 PC 上用 node 跑单测调 UI 逻辑，再塞进笔里，而不是靠真机反复烧。

`probeEnv()`（:536）启动时会打印 `fs/Files/files/native/global` 模块、`$falcon.jsapi`、
`jsapi.fs`、`global` 的键名清单到 console.error，用于远程排障；`view()` 每次画面变化时打一行
`视图[page] ... 块: ...` 摘要（内容不变不重复打）。

### 踩过的坑（源码注释里写明的设备约束）
1. **依赖追踪只看顶层属性**：「聊天态全部拍平为顶层属性：falcon 只对渲染中直接读取的属性做
   依赖追踪，嵌套对象深处的变更不触发重绘」（app.js:503）。所以所有聊天状态
   （chatId/msgsJson/chatRunning/ctxPct/...）都是 `data()` 的顶层字段，消息用 `msgsJson` 字符串存，
   改完还要 `self.rev++` 强制刷新。
2. **滚动交给原生 `<scroller>`**：「原生手势 + 惯性，丝滑且不触发重渲染」（app.js:1069）。
   `scrollDirection/showScrollbar/overScroll/overFling` 同时写驼峰和连字符两种 attrs（兼容），
   `on scroll=onScroll`；贴底用 `$page.$dom.scrollToElement`，失效时改 `scKey++` 重挂 scroller
   把滚动量归零（`resetToLatest`，:1308）。
3. **点击不冒泡**：「全部用 click（div 包住，避免 text 不触发）」（app.js:1265）——
   与本工程早先记录的结论一致。
4. **不用动态 style**：宽度量化成静态 class，避开 falcon 的坑（app.js:1067-1068）。
5. **样式单层组件**：不嵌套子组件，「避免样式注册在组件边界上失效」（app.js:1756）。

## 6. 当前实机状态（2026-11-14 采样）

| 检查 | 结果 | 含义 |
| --- | --- | --- |
| 设备在线 | serial `7EB0900008700970`，`adb shell auth` 密码 `125493` 认证成功 | 可读可写 |
| 笔上 `/userdata/dsh/` | **不存在** | 这个 app 装了但没成功连过服务器（或缓存被清）——`ensureDirs` 只在启动时建目录 |
| 本机 3080 端口 | **无监听** | PC 侧网关此刻没在跑 |
| 本机 IPv4 | `192.168.101.31` | 与写死的 `192.168.1.119` **不同网段**，默认地址现在连不通 |
| PC `pen-gateway` 插件 | 本机 `.dsh/profiles/desktop/node_modules` 及 DSH 安装里**未找到** | 网关插件源码不在本工程/本 profile，需另找或在 setup 页改地址 |

结论：**笔端客户端是完整的，但要真正用起来，PC 侧必须装 `pen-gateway` 插件、让 dsh web 监听
3080，并在 app 的 setup 页（或 `/userdata/dsh/cfg`）把地址改成 PC 当前可達 IP**。
当前这套默认值是作者当时局域网（192.168.1.x）留下的。

## 7. 与本工程的关系 / 可复用点

- **不是 LoliCVi 移植链的产物**：它没有 `libs/libjsapi_bridge.so`、没有 `*.js.bin`、
  没有多文件 cert，是另一条独立路线（手写单文件 + falcon 装配），appid 也不在
  `8001687764241341` 系列里。
- **但它验证了本工程的几条核心结论**：QuickJS 20200705、`setViewPort(960)`、
  div 包 text 绑 click、静态 class 优于动态 style、点击不冒泡。
- **可直接抄的运行时技巧**：fs 无 writeFile 时用 `downloadFile` 回显落盘、
  storage 两段式签名探测、系统 IME + 屏幕键盘双通道、长轮询失败自动降级、
  `rev++` 强制重绘、40 条/80 行渲染护栏、`__DSHPEN_UI` 暴露给 node 单测。
  这些对 `projects/browser-miniapp`、`projects/cvi_port_device`、`projects/randompic`
  的后续开发都适用。
- **二次开发入口**：`$falcon.__loadModuleDefault` + `App.__pages` 的装配方式，
  意味着可以不用 aiot-vue-cli 也能手搓一个单文件 amr；
  插件系统 `__DSHPEN.register` 是现成的扩展点。
- 若要做 PC 侧：`/api/pen/*` 的 14 个端点就是完整的契约，可照此实现一个本地网关
  （路径式 `/s/<id>`、`/h/<hex>` 必须无 query）。

## 附：文件位置

- 设备原文：`work/dsh-miniapp-device/app.js`、`manifest.json`、`ios_icon.png`
- 设备工具：`tools/device/youdao_adb.py`（`apps` / `pull` / `sh` / `install` / `capture`）
- 相关历史文档：`docs/上游miniapp仓库对照分析.md`、`docs/aiot-vue-cli说明.md`、
  `docs/工具链状态与使用办法.md`
