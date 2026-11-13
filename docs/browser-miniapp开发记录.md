# browser-miniapp 开发记录（S6P / CVI）

> 目标：在 S6P 词典笔（CVI cv182x / ARMv7 / Buildroot）上跑一个能取网页并显示文字的小程序。
> appid `8001793132491307`　设备 `7EB0900008700970`　当前可用版本 **6.5.0**

**状态：已跑通，支持分页。** 书签页正常渲染，抓取网页成功，长文自动分页（实测 592 字符 → 11 页），
翻页按钮可用，网络失败有重试与错误提示。

![书签页](img/browser-home.png)
![第 1 页](img/browser-page1.png)
![第 2 页](img/browser-page2.png)
![网络错误](img/browser-error.png)

---

## 一、决定性参考：loli 应用商店里的 test(x7p 浏览器)

`work/_extract_800177/`（appid `8001779591038449`，`wpe4ydpv2`）是唯一一个可直接运行的浏览器形态小程序，
它的 `app.js` 提供了**权威范式**，之前所有卡点都是因为偏离了它。关键三段：

```js
// 1) meta —— 缺了它框架不建 Vue，页面永远黑屏
App$1.meta = {
  pages: { index: 'pages/index/index.js' },
  props: {},
  options: { style: { lessPaths: ['styles'] } }
};
App$1.meta.isSingleJsBundle = false;

// 2) App 类必须挂到这个全局，别的位置无效
$falcon.__AppClazz = App$1;

// 3) 模块加载器必须 async，且返回 mod.default（不是模块对象）
$falcon.__loadModuleDefault = async function (fileName) {
  const pagePath = './' + fileName + '.js';
  let mod = await import(pagePath);
  return mod.default;
};
```

它的 `index.js` 尾部同样关键——**default 导出的必须是 Page 子类**，组件交给 `setRootComponent`：

```js
var IndexComponent = _exports;          // 带 render/_compiled/_scopeId/style 的组件对象

class PageIndex extends BasePage {
  onLoad(options) {
    super.onLoad(options);
    this.setRootComponent(IndexComponent);   // ← 挂载点
  }
}
export { PageIndex as default };
```

---

## 二、完整约定清单（每条都在设备上实测过）

| # | 结论 | 反例 / 证据 |
|---|---|---|
| 1 | 字节码**必须设备端编译** | Windows `libquickjs.dll` 产出 `tag=0x02`、version=2；设备要 version=1 → `SyntaxError: invalid version (2 expected=1)` |
| 2 | 编译要带**模块加载器** | 无 `JS_SetModuleLoaderFunc` 时，任何含 `import` 的模块编译失败：`could not load module 'xxx.js'` |
| 3 | 模块名 = 包内文件名（含 `.js`） | 编译产物必须叫 `index.js.bin` 才能对应模块 `index.js` |
| 4 | 依赖模块需与源文件同目录 | `import './base-page-xxx.js'` 按源文件所在目录解析 |
| 5 | App 挂 **`$falcon.__AppClazz`** | 只挂 `globalThis.__AppClazz` 不生效 |
| 6 | 必须有 **`App.meta`** | 缺 meta 时 App 生命周期能跑，但 Vue 永不创建，屏幕恒黑（847 B 纯色） |
| 7 | `$falcon.App` / `Page` 是 ES class | 用 `class extends` + `super()`；普通函数 + `.call(this)` 会报 `class constructors must be invoked with 'new'` |
| 8 | 构造函数里**不要**赋值 `$data` / `$mvvmEnv` | 一写就被框架 setter 打断，连 `onShow` 都不触发 |
| 9 | 页面 default 导出 **Page 子类** | 导出组件对象 → `index mounted` 不出现 |
| 10 | 组件对象要补齐 `render/staticRenderFns/_compiled/_scopeId/themes/style/__file` | 缺 `_compiled` 时 Vue 会把它当未编译模板 |
| 11 | `console.log` **不落盘** | 设备 `/userdata/applog/loglevel = 0`，只有 `console.warn` 进 `YD_PEN_APP.log` |
| 12 | 设备**没有 curl** | `which curl` 空，只有 busybox `/usr/bin/wget` |
| 13 | 网络用 **`$falcon.jsapi['http.request']`** | `$falcon.jsapi` 共 16 项：`http.request` / `downloadFile` / `downloadNoCache` / `downloadAndUnzip` / `storage.*` |
| 14 | `http.request` 返回 **JSON 包装** | 形如 `{"result":"<html>…"}`，需解包后才是 HTML；且正文里有字面 `\n` 转义 |
| 15 | 失败时返回 `{"error":3,"result":"{\"errorMessage\":\"curl … errorCode: 28\"}"}` | `error≠0` 必须当错误处理，否则会把错误信息当正文渲染；`28` = 超时，`3` = URL/域名问题 |
| 16 | 设备网络对境外站点不稳 | 同一 HN 地址有时 35639 B、有时超时；已加自动重试一次 + 45s 超时 |

---

## 二·五、分页实现

设备视口 960×266 逻辑像素，正文可用高度只有约 154px，靠滚动体验很差，因此采用**显式分页**：

```js
const PAGE_LINES = 6;     // 行高 24px，154/24 ≈ 6
const LINE_UNITS = 118;   // 每视觉行容量（ASCII=1，中日韩=2）

function paginateText(text) { … }   // 按视觉宽度折行，再按页切分
```

- `data` 里存 `pages[]` + `pageIndex`，翻页只改索引，不重新请求
- `pageContent` 是 computed，render 用它
- 底栏：`上一页` / `n / 总数` / `下一页`，到边界时按钮变暗（`pg-btn-off`）
- 实测：阮一峰博客 592 字符 → 11 页，翻到第 2 页正文正确变化

---

## 三、构建与部署

```bash
# 编译 + 打包 + 安装 + 抓日志（一条命令）
python projects/browser-miniapp/build_bc.py -v 6.5.0

# 只打包
python projects/browser-miniapp/build_bc.py -v 6.5.0 --no-install
```

产物：`releases/apps/browser-miniapp.<version>.amr`

**构建依赖**（换机器需自备）：

| 项 | 路径 |
|---|---|
| adb | `E:\A DL\adb.exe`（或设 `ADB_PATH`） |
| 设备端编译器 | `projects/browser-miniapp/tools/qjsc_mod`（带模块加载器，ARM32 ELF） |
| 原生库 | `libs/installed_cvi_spell.so`（9,477,652 B，md5 `55c1e593…`） |
| zig（重编编译器才需要） | `C:\Users\34784\AppData\Roaming\Python\Python314\site-packages\ziglang\zig.exe` |

重新交叉编译 `qjsc_mod`：

```bash
zig cc -target arm-linux-gnueabihf.2.23 -Os \
  -I vendor/quickjs-win64/include/quickjs \
  -o projects/browser-miniapp/tools/qjsc_mod \
  projects/browser-miniapp/tools/qjsc_mod.c \
  libs/libquickjs_device.so
```

### 安装后的验证动作

```bash
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/x.amr"
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli start 8001793132491307"
adb shell "grep -a browser /userdata/applog/YD_PEN_APP.log | tail -10"
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli capture /tmp/s.png"
adb pull /tmp/s.png
```

正常应看到：

```
[browser] onLaunch → setViewPort(960) ok → useDefaultBasePageClass ok
[browser] BasePage.onLoad → index mounted → onShow → BasePage.onShow
[browser] fetch https://… → raw response len=… → unwrapped json field #0 → rendered N chars in M pages
```

---

## 四、已验证无效的做法（不要再试）

| 做法 | 结果 |
|---|---|
| Windows DLL 编译字节码 | `SyntaxError: invalid version (2 expected=1)` |
| 只改字节码首字节 `0x02→0x01` | 0x226 处仍有差异，仍不认 |
| 用 `penbili-port/tools/qjsc_cvi` 编译带 import 的模块 | `could not load module 'xxx.js'`（无模块加载器） |
| 只放 `.js` 源码不放 `.js.bin` | 框架先找 `.js.bin`，回退 `.js` 后报 `bytecode function expected` |
| `class App extends $falcon.App` 但缺 `App.meta` | 生命周期正常，Vue 永不创建，黑屏 |
| 导出组件对象当页面 default | `index mounted` 不出现 |
| 覆盖 `Object.assign` 拦截框架调用 | 框架内部持有引用，拦不到 |
| 用 `console.log` 调试 | 不落盘（loglevel=0） |
| `adb shell input tap` | 设备无 `input` 命令 |
| 杀 `miniapp` 主进程 | 服务停止，`start` 报 `Error connect start failed` |
| 用 `git show > file` 导出源码到 PowerShell | 写出 **UTF-16 LE**（BOM `FF FE`），设备端编译报 `SyntaxError: unexpected character` |

---

## 五、产物清单

| 路径 | 说明 |
|---|---|
| `build_bc.py` | 设备端编译 + 打包 + 安装 + 抓日志（当前主线） |
| `build_js.py` | 纯 `.js` 源码打包（**已证伪**，留作对照） |
| `build_hello_js.py` | 最小 `.js` 验证包（同上，留作对照） |
| `build_device.py` | 早期字节码版（被 `build_bc.py` 取代） |
| `bc_local.py` | Windows 侧编译（仅格式对比，产物设备不认） |
| `src/app.js` | App 入口：meta / __AppClazz / __loadModuleDefault |
| `src/base-page-bd62aef9.js` | BasePage（class extends `$falcon.Page`） |
| `src/index.js` | 浏览器页面：组件对象 + Page 子类 + render + 分页 |
| `src/probes/probe_app*.js` | 33 个探针，逐步定位约定的过程记录 |
| `tools/qjsc_mod.c` | 带模块加载器的设备端编译器源码 |
| `tools/qjsc_mod` | 交叉编译产物（ARM32 ELF） |
| `tools/bcdump_cvi.c` | 字节码 atom / 字符串查看器 |
| `tools/tap_cvi.c` | 触摸注入工具（**注入未生效**，见下） |

---

## 五·五、书签点击 bug（已修复）

### 症状

主页点书签无任何反应。

### 根因

```js
for (var i = 0; i < _vm.bookmarks.length; i++) {
  items.push(_c('div', {
    on: { click: function () { _vm.open(_vm.bookmarks[i]); } }   // ← 闭包捕获 var i
  }, ...));
}
```

`var i` 被所有回调**共享**，循环结束后 `i === bookmarks.length`，
点击时 `_vm.bookmarks[i]` 是 `undefined`，`open(undefined)` 里访问 `.url` 抛异常 → 页面无反应。

### 为什么一直没被发现

之前 `mounted` 里有一段「自动抓取默认页」的调试代码，启动后 600ms 就跳到网页页，
用户根本看不到书签列表，也就点不到。这个 bug 被那个调试逻辑**掩盖**了。

### 修复

1. 用 IIFE 捕获当前书签对象，每层（div/badge/text）绑同一个 `onTap`
2. `open()` 增加防御：接受对象或字符串，地址为空时 `setError('书签地址为空')`，并打日志
3. 移除 `mounted` 里的自动抓取（保留一个极短的 `setTimeout` 让框架推进生命周期）

### 验证情况

- ✅ `open()` 链路：在 `mounted` 里直接调 `open(bookmarks[0])`，日志完整走通
  `open -> "https://m.baidu.com/"` → `fetch` → `rendered 54 chars`，证明点击处理逻辑本身正确
- ⚠️ 触摸注入：`tools/tap_cvi` 向 `/dev/input/event2`（`axs_ts`，miniapp 正在读）写入
  单点/MT 两种协议均未触发 `open`，**未能自动验证真实触摸点击**，需人工在设备上点一次确认

---

## 六、后续可做

1. **输入框**：目前只有书签快捷入口，没有地址栏输入（需要键盘模块 `tools_keyboard` 的输入能力）
2. **回退栈**：`主页/刷新` 之外再加「后退」
3. **跳页**：页数多时（如 11 页）逐页翻较慢，可加「首页/末页」或页码跳转
4. **真·渲染 HTML**：当前是 HTML→纯文本。若要排版，可考虑复用 WPE 那套 `libjsapi_browser.so`（但那需要 ARM64 的 WPE WebKit，S6P 不适用）
