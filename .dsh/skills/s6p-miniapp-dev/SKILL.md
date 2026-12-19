---
name: s6p-miniapp-dev
description: 在 S6P（CVI cv182x/ARMv7/QuickJS 2020-07-05）上编写或修改有道词典笔 miniapp 时使用，覆盖框架契约、$falcon/bridge/global 能力边界与构建部署排查。
---

# S6P 词典笔 miniapp 开发

适用：有道词典笔 S6P（CVI cv182x、ARMv7、Buildroot、QuickJS **2020-07-05**）上的 falcon miniapp（`.amr`）。先看本页，再查 `docs/接力开发交接文档.md` §3、`docs/S6P应用开发模板.md`、`docs/qjsc编译链路打通.md`、`docs/输入法修复说明.md`。参考：`projects/randompic`（qjsc+Python 打包、bridge/IME/相册）、`work/loli3-rewrite/ui`（aiot-vue-cli+Vue 3）、`projects/browser-miniapp`（Vue 2 手工 render）。

---

## 1. 设备能力边界（先记死）

- `$falcon.jsapi` **只有 16 项**：`http`（`request` / `downloadFile` / `downloadFileNoCache` / `downloadAndUnzip`）+ `storage`（`getStorage` / `setStorage` / `getStorageInfo` / `getGlobal` / `clear…`）。**没有** shell / exec / 文件读 / 文件写 / 目录列表。`$falcon.jsapi` 里没有 `readFile`、没有 `startTextEdit`。
- **权限按模块授予**，不是按包：把探针塞进已有应用的页面槽位也拿不到 `require`。
- 没有 canvas / WebGL / 音频；组件只有 `div` / `text` / `image`。设备端没有 `curl`、`am`；开视频只能 `bridge.Shell.openSystemVideo(本地路径)`，要先落盘。
- **视口**：规范 960×400 逻辑 / 260×640 物理；实测机 PineApple V0 为 **170×560**（stride 688），模板用 `setViewPort(170)`，randompic 取 `$falcon.env.screenWidth`、兜底 `setViewPort(1020)`。设计前确认目标机宽度，改后上机复核是否被裁切。
- **日志**：`console.log` **不落盘**（设备 loglevel=0），只有 `console.warn` / `console.error` 进 `/userdata/applog/YD_PEN_APP.log`。调试一律 `console.warn('[前缀] ...')`。测试前清日志用 `: > /userdata/applog/YD_PEN_APP.log`（别删文件）；息屏会中断测试。
- **抓屏**：`adb shell "cat /dev/fb0 > /tmp/s.raw"` → `python tools/device/fb_to_png.py s.raw out.png 90`，按 170×560 / stride 688 解析。`captureFB` 不可靠，以 warn 日志为准。

### 1.1 网络与下载

```js
// http.request：两种键位都兼容；返回可能是 Promise 也可能是同步值
var fn = api.http.request || api['http.request'];
var r = fn.call(owner, { url: url, method: 'GET', timeout: 20000 });
// r 形如 {"result":"<html>..."}，要循环解包 result/data/body/text/content
// error≠0 必须当错误处理；28=超时，3=URL/域名问题
```

- `downloadFile` **必须传 `savePath`**（不传报 `error:3 "savePath is empty!"`）；`savePath` 被当**目录**，返回 `<savePath>/<hash>` 的落盘路径，先校验非空再 `cp` 到目标目录。
- **`downloadFile` 会丢 URL query**（实测网关收到空参数）：需要 query 的改路径式端点（如 `/f/img/<hex>`），或先 `http.request` 再落盘。
- `downloadFile` 返回 QuickJS 原生对象，`JSON.stringify` 可能抛异常 —— 直接读对象字段，**绝不能先转字符串再 `JSON.parse`**。
- 下载响应要防「下回来是 HTML/JSON 错误页」：校验大小 > 0 且非网页内容。

### 1.2 `bridge` 原生模块

```js
import bridge from 'bridge';   // 必须是这个写法，bridge 不是全局
// qjsc 编译：-m -M bridge（依赖链上每个模块都加）
```

- `globalThis.bridge === undefined`；`import ... from './bridge'` 直接编报 `cannot open /tmp/bridge`，`./bridge.js` 能编但退化成普通模块、**不触发注入**。
- 不带 `-M` 报 `could not load module filename 'bridge'`。`-M` 可重复、不能逗号分隔；只对源码真 import 的模块放行。
- `bridge` 需包内带 `libs/libjsapi_bridge.so`（从 `libs/` 或 `work/loli_ref/` 取），否则 `ReferenceError: 'bridge' is not defined`。纯 JS 包不需要它。
- 可用模块：`Shell`、`Video`、`Audio`、`Files`、`Fetch`、`RimeIme`、`Dbase`。randompic 用 `bridge.Shell.exec(cmd)` 落盘/列目录、用 cp/md5 做保存校验。

### 1.3 系统输入法：只有 `global` 模块

- **`$npage.startTextEdit` 不存在**，调了会被 `try/catch` 静默吞掉 —— 「输入框点不开」的根因。
- 唯一入口：原生 `global` 模块，`new Global().startTextEdit(json) -> uuid`，结果经 `textEditFinished` 事件 `(uuid, jsonData)` 回调（`jsonData` 含 `editConfirmed` / `text`），完事 `closeTextEdit(uuid)`。

```js
// 主路径：动态 import('global')，不需要 -M；静态 import 则必须 -M global
import('global').then(function (m) {
  var G = m.default || m;
  var gm = (G.Global && typeof G.Global === 'function') ? new G.Global() : G;
  var onDone = function (uuid, jsonData) {
    var res = JSON.parse(jsonData || '{}');
    if (gm.closeTextEdit) gm.closeTextEdit(uuid);
    if (res.editConfirmed) { console.warn('[ime] ' + res.text); }
  };
  gm.textEditFinished.on(onDone);          // 先挂监听，再起编辑
  gm.startTextEdit(JSON.stringify({
    text: '', placeholder: '请输入', autofocus: true, maxlength: 200,
    showCursor: true, inputType: 'ZhCNPreferred',
    multiLinesEditVisible: false, enterButtonText: '确认'
  }));
});
```

- 取不到句柄时逐级回落：`require('global')` → `globalThis.Global` → 报 `global 模块不可用`。`randompic` 的 `ensureGM` 是现成实现（动态 import + 1.8s 超时回落）。
- 兜底：若动态 import 仍取不到句柄，改静态 `import gm from 'global'` 并在 qjsc 加 `-M global`（`docs/笔上DSH-黑屏修复.md` 实测路径）。

---

## 2. 框架契约（App / Page / render）

### 2.1 `app.js` 骨架

```js
class PageRes extends $falcon.Page {
  constructor() { super(); this.falconOnTokens = []; }
  on(n, c) { var t = $falcon.on(n, c); this.falconOnTokens.push([t, n]); return t; }
  release() { this.falconOnTokens = []; }
}
class BasePage extends PageRes {
  onLoad(o) {} onShow() {} onHide() {} onUnload() { this.release(); }
  beforeVueInstantiate() {}
}
class App extends $falcon.App {
  onLaunch(o) { super.onLaunch(o); try { this.setViewPort(170); } catch (e) {} }
  onShow() { super.onShow(); } onHide() { super.onHide(); } onDestroy() { super.onDestroy(); }
}
App.meta = { pages: { index: 'pages/index/index.js' }, props: {},
             options: { style: { lessPaths: ['styles'] } } };
App.meta.isSingleJsBundle = false;
$falcon.__AppClazz = App;                       // 挂 globalThis 无效
$falcon.__loadModuleDefault = async function (fileName) {
  var mod = await import('./' + fileName + '.js');
  return mod.default;                            // 必须 async 且返回 mod.default
};
```

- 缺 `App.meta` → 生命周期正常但 **Vue 永不创建，黑屏**。
- `App.meta.pages` 的值是包内模块名；页面清单**编译进 `app.js.bin`**，不在 `manifest.json` 里。
- `__loadModuleDefault` 未命中不能返回 `null`（框架解引用 `PageClass.prototype` 崩溃，`cannot read property 'prototype' of null`）；实测 launcher 可能传 `--index`，要做页面名映射兜底。
- 不要调 `$falcon.useDefaultBasePageClass(...)`（实测报 `DefauBasePageClass must extend from $falcon.App`）。必须 `class X extends $falcon.App/Page`；`X.call(this)` 报 `class constructors must be invoked with 'new'`。构造函数里不要赋值 `$data` / `$mvvmEnv`（会打断框架 setter、`onShow` 都不触发）。

### 2.2 页面组件（手工 render 版）

```js
var script = { name: 'index', data: function () { return { msg: 'Hello', n: 0 }; },
  mounted: function () { console.warn('[B] mounted'); },
  methods: { tap: function () { this.n++; } } };
var style_0 = { '_': {
  root: { width: '100%', height: '100%', backgroundColor: '#0d1b2a',
          display: 'flex', flexDirection: 'column', paddingTop: '20px' },
  btn: { width: '200px', height: '56px', backgroundColor: '#5a8dee',
         display: 'flex', alignItems: 'center', justifyContent: 'center' }
} };
var render = function () {
  var _vm = this;                                 // 首行必须是 var _vm = this
  var _c = _vm._self._c || _vm.$createElement;
  return _c('div', { staticClass: ['root'] }, [
    _c('text', { staticClass: ['btn'], on: { click: function () { _vm.tap(); } } },
       [_vm._v(_vm._s(_vm.msg))])               // 事件不冒泡：子 text 也要绑
  ]);
};
var _exports = script;
_exports.render = render; _exports.staticRenderFns = [];
_exports._compiled = true;                        // 缺它 Vue 当未编译模板
_exports._scopeId = 'data-v-min'; _exports.themes = {};
_exports.style = Object.assign({}, style_0['_']);
_exports.__file = 'pages/index/index.js';

class PageIndex extends BasePage {
  onLoad(options) { super.onLoad(options); this.setRootComponent(_exports); }
}
export { PageIndex as default };                  // default 必须是 Page 子类
```

- 缺 `_compiled` / `_scopeId` / `style` / `__file` 任一 → 黑屏；default 导出组件对象 → `mounted` 不触发。
- 跨模块共享用 `globalThis.__BasePage = BasePage` 桥接（module 间 import 不可靠）。返回桌面/切页用 `$falcon.navTo('desktop', {})`；物理返回键 `this.$page.$npage.setSupportBack(true); this.$page.$npage.on('backpressed', this.back)`，`beforeDestroy` 里 `off`。`onUnload`/`beforeDestroy` 清 `$falcon.on` token、timer、interval。

### 2.3 样式与图片

- Weex CSS 子集：**只单类选择器 + flex**；避免 `box-shadow`、`border` 简写、`display:none`、`overflow:scroll`、多类选择器。
- 图片放工程根 `images/`，模板写 `:src="require('./images/x.png')"`（静态 `src` 不会被 `transform-require` 改写）。**构建必须在 `ui/` 目录下执行**：产物图片名是 `md5(path.relative(appRoot, 原始id))`，cwd 不对就对不上。
- `image` 的 `src` 协议（真机实测，稳定性排序）：`file:///userdisk/...`（最稳，首选）> `data:image/jpeg;base64,...` ≈ `base64://...` > `http(s)://`。本地图默认 `file://`，`error` 再退 data/base64；base64 稳妥上限 <4MB。
- 触摸环境 `click` 不可靠：全屏关闭只认 `touchend` 真轻点，别用「滑动后 suppress 吞 click」。

---

## 3. 构建链路（两条路，任选）

### 3.1 qjsc + Python 打包（`projects/randompic/build.py`、`projects/omorashi/build.py`）

```text
1) 写 app.js + pages/index/index.js（可 import bridge from 'bridge'）
2) cwd 切到 js 目录后：qjsc -m -M bridge -N qjsc_app_js -o app.js.c -c app.js
   （-M 按需：bridge/静态 import global；动态 import 不需要）
3) 从 C 的 const uint8_t[] 提取字节写 app.js.bin；清掉 .json 调试映射
4) 校验首字节 == 0x01
5) 打包 ZIP：manifest.json + *.js.bin（可选 libs/libjsapi_bridge.so）
```

- 编译器必须是 `vendor/aiot-qjsc/qjsc20200705.exe`（或工程自带副本 + dll）。其他 quickjs 产 `0x02`，设备报 `SyntaxError: invalid version (2 expected=1)`；只改首字节报 `invalid atom index`。
- 必须 `-m` 且 cwd 在文件目录、用**相对文件名**；绝对路径会进 atom 表。
- `manifest.json`：`appName` / `version` / `appid` / `icon` / `quickjs:{version:'20200705',bigNum:false}` / `props` / `cert`。`cert` 是每个包内文件的 `{size, md5}`；改任何文件都要重算（`manifest.json` 与 `app_icon.png` 不计入）。
- **`manifest` 必须带 `props`**，纯 JS 包给 `props: {}` 即可；要从桌面图标进入，`props.addDesktop` 各平台为 `true`（见 randompic 的 32 平台表）。缺 props/为 null → 桌面点击进入黑屏，但 `miniapp_cli start` 不受影响。
- 产物字节每次构建浮动（ZIP 时间戳、键顺序），md5 不可复现；验收看结构：条目数、cert 全过、`.js.bin` 首字节 `0x01`、appName。

### 3.2 aiot-vue-cli（`work/loli3-rewrite/ui`，Vue 3 + TS）

```powershell
cd work\loli3-rewrite\ui
node build-inject.js          # 绕过 cli.js 的 dev-server 依赖；必须在 ui/ 下跑
```

- 构建前先备份 `ui\*.amr` 到 `artifacts\`：**构建失败可能先删旧产物**；成功后产物落盘比进程退出晚 1–3 秒，别立刻读。
- `build-inject.js` 直接调 `deviceBuild({ compress:true, qjsc:true, pack:true })`，绕开 Node 24 已移除的 `process.binding('http_parser')`（用 `pnpm.mjs` 不是 `pnpm.cjs`）。
- `app.json` 里 `pages` 每个键必须在 `src/pages/<名>/` 下有 `.vue`，否则 rollup 报 `Entry module cannot be external (src/pages/xx.vue)`、构建 exit=1；`app.json` 顶层要有 `props`。`src/app.js` 仍要 meta / `__AppClazz` / `__loadModuleDefault` 等契约。

---

## 4. 部署与验证

```bash
adb push x.amr /tmp/x.amr
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli uninstall <appid>"
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/x.amr"
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli start <appid> <page>"
adb shell "cat /userdata/applog/YD_PEN_APP.log"
```

- 必须设 `LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs`；`start` 参数 `<appid> <模块名>`，不带 `--`。
- `miniapp_cli start` 对已运行应用**不会重新加载**，须 uninstall → install。
- adb 认证：`adb shell auth`，密码 `125493`（重启失效）。
- 确认渲染：先看 `[前缀] mounted`（warn）日志。

---

## 5. 坑表（全部实测）

| 现象 / 症状 | 根因 | 处理 |
|---|---|---|
| 启动正常但永远黑屏 | 缺 `App.meta`；或组件缺 `_compiled/_scopeId/style/__file` | 补 meta 与组件元信息 |
| `cannot read property 'prototype' of null` | `__loadModuleDefault` 未命中返回 null（launcher 传 `--index`） | 页面名映射兜底，返回组件/类 |
| `prototype of undefined` / `not a function` | `__loadModuleDefault` 返回模块对象而非 `mod.default`；或不是 async | 改成 `async` 返回 `mod.default` |
| mounted 不触发 | 页面 default 导出组件对象，不是 Page 子类 | 导出 Page 子类，`onLoad` 里 `setRootComponent` |
| 点击无反应 | 事件不冒泡；只给 div 绑了 click | div 与子 text 都绑 `@click` |
| 输入框点不开 | 调了不存在的 `$npage.startTextEdit` | 走 `global` 模块 `new Global().startTextEdit` + `textEditFinished` |
| `global 模块不可用` / 输入法失效 | 静态 import 但没 `-M global`；或只取了 `globalThis.global` | 动态 `import('global')`，或静态 import + `-M global` |
| `could not load module filename 'bridge'` | 缺 `-M bridge` | qjsc 加 `-M bridge`（整条依赖链） |
| `ReferenceError: 'bridge' is not defined` | 没 import 或包内没带 `.so` | `import bridge from 'bridge'` + 包内 `libs/libjsapi_bridge.so` |
| 桌面点击进入黑屏，start 正常 | manifest 缺 `props` / `props=null` | manifest 写 `props:{}` 或 `addDesktop` |
| `entry module cannot be external ...vue` | `app.json` 声明了页面但 `.vue` 缺失 | 补齐每个页面目录的 `.vue`/`.ts`/`.less` |
| 图片 404 / 显示裂图 | 图片 require 路径写错、构建 cwd 不对 | `:src="require('./images/x.png')"`，cwd=`ui/` |
| `downloadFile` 返回空参数 | 丢 URL query；或没传 `savePath` | 路径式端点，或传目录 `savePath` 并读返回路径 |
| `http.request` 结果像网页 | 没解包 `result`；或 `error≠0` 没判 | 循环解包 + error 检查 |
| `console.log` 什么都没打 | log 不落盘 | 改用 `console.warn` |
| `bytecode function expected` | 包内只有 `.js` 没 `.js.bin`，或 `single-js-bundle` 与实际不符 | 真编译 `.js.bin`，首字节 `0x01` |
| 构建后旧产物消失 | `build-inject.js` 失败会先删 `*.amr` | 每次构建前备份 |

---

## 6. 开工检查清单

1. 确认目标机 `$falcon.env.screenWidth` / 已实测 `setViewPort` 宽度；布局按它写。
2. 要 shell/文件 → `bridge` + `libs/libjsapi_bridge.so` + `-M bridge`；只要网络/存储 → 纯 `$falcon.jsapi` 16 项，别引入 `.so`。
3. 输入框用 `global` 模块（不是 `$npage.startTextEdit`）。
4. `app.js`：`App.meta`、`$falcon.__AppClazz`、`async __loadModuleDefault` 返回 `mod.default`；组件 meta 七件套齐；图片 `require('./images/x.png')`，cwd=`ui/`。
5. 构建后：`.js.bin` 首字节 `0x01`、cert 全过、manifest 有 `props`；uninstall → install → start，读 warn 日志。
