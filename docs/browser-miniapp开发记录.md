# browser-miniapp 开发记录（S6P / CVI）

> 目标：在 S6P 词典笔（CVI cv182x / ARMv7 / Buildroot）上跑一个能取网页并显示文字的小程序。
> appid `8001793132491307`　设备序列号 `7EB0900008700970`

---

## 一、已打通（每一条都在设备上实测）

| # | 结论 | 怎么验证的 |
|---|---|---|
| 1 | `.amr` 的 `app.js.bin` **必须是设备端编译的字节码** | Windows 的 `libquickjs.dll` 产出 `tag=0x02`（MODULE），设备读它报 `SyntaxError: invalid version (2 expected=1)`；设备端 `qjsc_cvi` 用 `JS_EVAL_TYPE_MODULE\|COMPILE_ONLY` 产出 `tag=0x01`，可加载 |
| 2 | 必须用 `tools/qjsc_cvi` 在**设备上**编译 | 本机 DLL 与设备库**不是同一版本**（设备期望 version=1，DLL 写 2），无法本地替代 |
| 3 | App 要挂到 **`$falcon.__AppClazz`** | 只挂 `globalThis.__AppClazz` 时框架不实例化；挂 `$falcon.__AppClazz` 后 `App ctor` 立即触发 |
| 4 | `$falcon.App` / `$falcon.Page` 是 **ES class** | 普通函数写 `$falcon.App.call(this)` 报 `class constructors must be invoked with 'new'`；用普通 function + `Object.create($falcon.App.prototype)`、**不调用父构造**即可（BR3 实测） |
| 5 | **构造函数里不要赋值 `$data` / `$mvvmEnv`** | 一旦在 ctor 里写 `this.$data = {}`，框架的 setter 链会把后续初始化打断（v10/v11 实测：只到 `registered` 就没了） |
| 6 | App 实例需要 **`$meta` 生命周期表** | 缺它时 `_performAppLifeCycle -> showApp -> trigger('show') -> app.$meta.show` 报 `cannot read property 'show' of undefined` |
| 7 | 页面走 **`__pages` + `__loadModuleDefault`** 约定 | 框架实际调用 `__loadModuleDefault("index")`，参数是 `__pages` 里的模块名 |
| 8 | `__loadPage` 可被**覆盖**，且第 5 参就是 **Vue 构造器** | 实测签名 `__loadPage(mod, name, cfg, pageId, Vue, options)`；`cfg = {id, config:{env}, Vue:fn}` |
| 9 | `Page` 类由框架 `new`，`onLoad`/`onShow` 会被调用 | 返回 Page 类（非实例、非模块对象）时，`BasePage.onLoad`、`BasePage.onShow` 都被触发 |
| 10 | **设备没有 curl**，只有 busybox `wget` | `which curl` 空；`/usr/bin/wget` 存在（BusyBox v1.33.0） |
| 11 | 网络能力在 **`$falcon.jsapi`**，共 16 项 | 含 `http.request`、`http.downloadFile`、`http.downloadFileNoCache`、`http.downloadAndUnzip`、`storage.*` |
| 12 | `setViewPort(960)` 有效 | 日志 `viewPort=960x266` |

### 关键代码骨架（已验证部分）

```js
// app.js（用 qjsc_cvi 以 MODULE 模式编译成 app.js.bin）
App.prototype = Object.create($falcon.App.prototype);   // 不要 call 父构造
function App() { this.$meta = { launch:'onLaunch', show:'onShow', hide:'onHide', destroy:'onDestroy' }; }
$falcon.__AppClazz = App;                                // ← 必须挂这里
```

```js
// __loadModuleDefault 返回「Page 类」而不是实例或模块对象
function __loadModuleDefault(path) { return IndexPageClass; }
```

---

## 二、未打通：页面渲染

**现象**：App 能启动、`onLaunch`/`onShow` 都执行、`$root` 能创建，但屏幕始终黑屏（`capture` 输出恒为 847 字节）。

**最后一道坎**：

```
TypeError: cannot read property '$mvvmEnv' of undefined
    at $mount
```

- `new Vue({...})` 成功（`vm created`）
- `vm.$mount()` 失败：框架 mount 路径里有一处 `vm.$mvvmEnv` 的来源对象是 undefined
- 已尝试：`Vue.prototype.$mvvmEnv`、`vm.$mvvmEnv`、`app.$mvvmEnv`、`$falcon.$mvvmEnv` 四点注入，均未解决
- `beforeVueInstantiate` 钩子**从未被调用** —— 说明覆盖 `__loadPage` 会绕开框架自己的 Vue 初始化

### 下一步方向（按优先级）

1. **不覆盖 `__loadPage`**，只提供 `__pages` + `__loadModuleDefault` + Page 类，让框架自己走完整 Vue 初始化（这是 loli 正常包的路子：它的 `index.js.bin` 只有 `render`/`_compiled`/`component`，不自己建 Vue）
2. 若仍不渲染，用 loli 的 `base-adba06a5.js.bin` 反推 `BasePage` 应有的完整成员
3. 兜底方案：不依赖 Vue 渲染，改用 `$falcon.jsapi.storage` + 直接操作视图层（需先确认 jsapi 是否有 DOM 级接口）

---

## 三、构建方式

```bash
# 编译 + 打包 + 安装 + 抓日志（一条命令）
python projects/browser-miniapp/build_device.py -v 2.x.y

# 只打包不安装
python projects/browser-miniapp/build_device.py -v 2.x.y --no-install

# 探针模式（改 src/probes/ 下的文件先改 build_device.py 的 --probe 指向）
python projects/browser-miniapp/build_device.py --probe -v 2.x.y
```

产物：`releases/apps/browser-miniapp.<version>.amr`

**构建依赖**（换机器需自备）：

| 项 | 路径 |
|---|---|
| adb | `E:\A DL\adb.exe`（或设 `ADB_PATH`） |
| 设备端编译器 | `projects/penbili-port/tools/qjsc_cvi`（已交叉编译好的 ARM32 ELF） |
| 原生库 | `libs/installed_cvi_spell.so`（9,477,652 B，md5 `55c1e593…`） |
| zig（重编 qjsc_cvi 时才需要） | `C:\Users\34784\AppData\Roaming\Python\Python314\site-packages\ziglang\zig.exe` |

交叉编译 `qjsc_cvi`（仅当需要重新生成时）：

```bash
zig cc -target arm-linux-gnueabihf.2.23 -Os \
  -I vendor/quickjs-win64/include/quickjs \
  -o projects/penbili-port/tools/qjsc_cvi \
  projects/penbili-port/tools/qjsc_cvi.c \
  libs/libquickjs_device.so
```

---

## 四、已验证无效的做法（不要再试）

| 做法 | 结果 |
|---|---|
| 用 `build_amr_v2.py`（Windows DLL 编译） | `SyntaxError: invalid version (2 expected=1)` |
| 只改字节码首字节 `0x02 -> 0x01` | 仍不匹配（0x226 处还有差异） |
| `$falcon.__AppClazz = App` 之外再挂 `globalThis` | 无额外效果，`$falcon` 是唯一入口 |
| `class App extends $falcon.App` | 能实例化，但 `onLaunch` 被 `launchApp:4810` 的 `assign` 卡住 |
| `Reflect.construct($falcon.App, ...)` + `return inst` | `TypeError: cannot convert to object` at `assign` |
| 在 ctor 里设 `this.$data` / `$mvvmEnv` | 构造被打断，`onShow` 都不再触发 |
| 覆盖 `Object.assign` 去拦截 | 框架用的不是全局引用，拦不到 |
| 自行 `new Vue(...)` + `$mount()` | `cannot read property '$mvvmEnv' of undefined` |

---

## 五、产物清单

| 路径 | 说明 |
|---|---|
| `build_device.py` | 设备端编译 + 打包 + 安装 + 抓日志 |
| `bc_local.py` | Windows 侧编译（**仅供格式对比**，产物设备不认） |
| `src/app_module.js` | App 入口（当前形态已验证到 onShow） |
| `src/index_page.js` | 浏览器页面组件（书签 + 抓取 + 渲染，待接入） |
| `src/probes/probe_app*.js` | 33 个探针，按编号记录每一步的实测结论 |
| `tools/qjsc_cvi` | 设备端字节码编译器（来自 penbili-port） |
| `tools/bcdump_cvi` | 字节码 atom 表 / 字符串查看器 |
