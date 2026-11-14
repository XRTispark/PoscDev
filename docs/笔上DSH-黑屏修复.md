# 笔上DSH miniapp「进入后黑屏」修复说明

- 日期：2026-11-14
- 目标应用：`笔上DSH`（appid `8001891010070002`，version `1.1.2`）
- 设备：有道词典笔 S6P 系（QuickJS 2020-07-05 / Buildroot，非 Android）
- 交付包：`work/dsh-fix/dsh_pen_fixed.amr`（**appid 仍是 `8001891010070002`，直接覆盖安装，桌面图标原样可用**）
- 修复后源码：`work/dsh-fix/app.final.js`（77141 B，明文，可阅读/二次开发）
- 构建脚本：`work/dsh-fix/build_final.py`（依赖 `build_F.py` 的 `make_js()` 与 `qjsc_compile()`）
- 验收脚本：`work/dsh-fix/install_final.py`

---

## 1. 现象

从桌面图标 / `miniapp_cli start 8001891010070002 --index` 进入应用，返回 `{"ret":0}` 但屏幕全黑，无任何 UI。
`miniapp_cli capture` 抓出来的是彩噪雪花图（560x170），`captureFB` 是竖屏监管信息页，两者都不可靠，不能用来判断是否真的黑屏。

## 2. 根因（两个独立致命错误，叠加）

日志位置：`/userdata/applog/DictPen_20261114_200105.log`（miniapp 进程 6284 的 stdout）。

### 2.1 包格式与 manifest 声明矛盾 + 静态 import 不存在

原包 `a/` 下只有**明文** `app.js`，但 `manifest.json` 写了 `"single-js-bundle": true`。框架因此去找字节码：

```
fpath(/userdisk/secondary/miniapp/data/mini_app/pkg/8001891010070002/a//app.js.bin) stat failed, errno 2.
fpath(/etc/miniapp/resources/framework/js_modules/fs.js.bin) stat failed, errno 2.
read jsfm file failed: /etc/miniapp/resources/framework/js_modules/fs.js
TypeError: bytecode function expected
TypeError: not a function    at launchApp (jsfm-nvue.js:4807)
TypeError: not a function    at loadPage  (jsfm-nvue.js:4866)
```

- `app.js:19-20` 有 `import globalModule from 'global';` 和 `import fsMod from 'fs';`。
- 设备框架 `/etc/miniapp/resources/framework/js_modules/` 只有 `events / qjs-dbus / util`，**没有 `fs`**，也没有 `fs.js` / `fs.js.bin`（全设备 find 无结果）。静态 `import ... from 'fs'` 在模块求值期就抛错，整个 `app.js` 加载失败。
- 注意：`fsApi()` 里原本写了运行时 `try/catch` 兜底，但**静态 import 在加载期就失败，兜底根本执行不到**，这是最隐蔽的一点。
- `global` 是设备注册的**原生模块**（同设备正常运行的「元素周期表」appid `8001749644971193` 的 `index.js:2` 同样 `import globalModule from 'global'`，并用 `new globalModule.Global()` / `startTextEdit` / `textEditFinished.on`），所以 `global` 必须保留，只有 `fs` 该删。

### 2.2 `__loadModuleDefault` 未命中返回 null，框架解引用崩溃

C/D/E 首轮实验（appid ...0091/0092/0093）日志：

```
cannot read property 'prototype' of null    at __loadPage (jsfm-nvue.js:4892)
```

设备 launcher 实际传给 `$falcon.__loadModuleDefault` 的 `pageName` 是字面量 **`--index`**（日志 `PageLifecycle->onNewOptions:... _pageName=--index.`），而 `App.__pages` 只注册了 `'index'`。原实现未命中就 `return null`，框架 `__loadPage` 首行 `const isPageClass = PageClass.prototype instanceof Page;` 直接抛 `cannot read property 'prototype' of null`。
（另见 randompic 的 `fpath(.../--index.js.bin) stat failed` / `ReferenceError: could not load module filename '--index.js'`，同一现象。）

## 3. 修复方案（4 处，最小改动）

在 `work/dsh-miniapp-device/app.js` 基础上做替换，产物 `work/dsh-fix/app.final.js`：

1. **删 `import fsMod from 'fs';`，保留 `import globalModule from 'global';`**，加 `var FS_CACHE;` 与注释说明。
2. **`fsApi()` 改成运行时探测**：`(typeof require === 'function') ? require('fs') : null` → 回退 `$falcon.jsapi.fs` → 全失败 `diag('缓存: fs 模块不可用，降级到 storage')`，结果缓存在 `FS_CACHE`。
   - 实测字节码模块里 `require` **未定义**，故这条链全部失败，缓存自动降级到 `storage`（`storage.getStorage/setStorage` 等，探测行可见）。功能不受影响：会话/配置仍可持久化。
3. **`__loadModuleDefault` 容错**：未命中 `App.__pages[fileName]` 时 `return _exports;`（本应用只有 1 个页面，任何 `pageName` 都返回它），修掉 `--index` 导致的 `prototype of null`。
4. **编译成字节码 + 重写 manifest**：用设备同版本 `qjsc -m -M global -N dshpen_fix_f -o app.final.js.c -c app.final.js`（`vendor/aiot-vue-cli/cli-libs/aiot-qjsc-tool/assets/bin/win32/qjsc20200705.exe`），从生成的 C 数组抽出字节写成 `app.js.bin`；manifest 保留 `single-js-bundle:true`、`quickjs.version=20200705`，并**补 `props.addDesktop`（32 个平台全 true）**顺带修好桌面点击链路（原包 `"props": null`）；cert 按 `app.js.bin` 的 size+md5 重算。

> `-M global` 是关键：`aiot-vue-cli` 的 `src/steps/qjsc.js` + `libs/qjsc.js` 对 internal/native 模块就是这么传的。生成的 C 原子表里可见 `globalModule`，设备加载器据此把静态 import 绑到原生模块。

## 4. 对照实验

| 变体 | appid | 主文件 | single-js-bundle | 结果 |
|---|---|---|---|---|
| 原版 | ...0002 | 明文 app.js | true | 黑屏（`bytecode function expected` / `not a function`） |
| C | ...0091 | app.js.bin | true | **渲染成功**，但 `global=null`（删了 global import，IME 失效） |
| D | ...0092 | 明文 app.js | 无 | `prototype of null`（早期版本，未加容错） |
| E | ...0093 | app.js.bin | 无 | `prototype of null`（早期版本，未加容错） |
| F | ...0094 | app.js.bin(-M global) | true | **渲染成功且 `global=[...,textEditFinished,...]`（IME 可用）** |
| **最终** | ...0002 | app.js.bin(-M global) | true | **同 F，覆盖原 appid** |

结论：**C 证明「字节码 + 删 fs + 容错 loadModule」能修黑屏；F 证明「加回 `-M global`」能同时恢复系统中文输入法**。最终包 = F 的源码 + 原版 appid。

## 5. 最终验收（21:20，用交付的同一个字节）

`uninstall 0002 → adb push dsh_pen_fixed.amr → install → start --index`，日志：

```
AppLifecycle->appCreated:*app=[... app.getAppName()=8001891010070002 ...]
[dshpen] 视图[list] 笔上DSH v1.1.2 / 192.168.1.119:3080 / 1块: 注:连接中…
[dshpen] screen 560x170 (env.custom) v1.1.2
[dshpen] 探测 ... global=[ocrStopChanged,...,textEditFinished,...]
[dshpen] 缓存: fs 模块不可用，降级到 storage
[dshpen] 首次使用：还没有服务器地址 → 进设置页
```

判定三项全绿：**Vue 已 mount 并渲染 / 黑屏三连错误消失 / 系统中文 IME 可用**。

## 6. 残留噪声（非本 app 问题）

仍有一条 `TypeError: not a function  at <anonymous> (jsfm-nvue.js:368)`，出现在 `WXInstance::onCreateFinish` 之后、所有成功变体里都有；且更早 20:01 其它 app（Entrance page 更新流程 `index-b78338c5.js`）也报同类 `not a function`。判为**框架层通用噪声**，与黑屏无关（黑屏时是 `launchApp/loadPage/__loadPage` + `bytecode function expected` + `read jsfm file failed`，这些已全部消失）。
曾试补 `App.meta.isSingleJsBundle = true;`（aiot-vue-cli 单 bundle 会生成），该噪声依旧，故按最小改动回退。

## 7. 下一步（不是黑屏，是网络配置）

修复后应用能正常进入，但会停在设置页 / 显示「连接中…」，因为它要连 PC 上的 DSH 网关 `http://192.168.1.119:3080`（`DEFAULT_SERVER`，网关 API `/api/pen/sessions|tail|prompt|new|cancel|health|...`）。当前本机 IP 是 `192.168.101.31` 且 3080 无监听，所以连不通。
需要在应用设置页把服务器地址改成实际 PC 的 IP，并确保 PC 端跑着该网关服务。详见 [笔上DSH-miniapp分析.md](笔上DSH-miniapp分析.md)。

## 8. 复现构建 / 重装命令

```powershell
$py = 'C:\Program Files\Thonny\python.exe'
$env:PYTHONIOENCODING = 'utf-8'
& $py 'work/dsh-fix/build_final.py'        # 生成 dsh_pen_fixed.amr
& $py 'work/dsh-fix/install_final.py'      # uninstall→install→start→读日志（需设备已 auth）
```

手工等价：

```sh
adb push work/dsh-fix/dsh_pen_fixed.amr /tmp/dsh_pen_fixed.amr
adb shell 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli uninstall 8001891010070002'
adb shell 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/dsh_pen_fixed.amr'
adb shell 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli start 8001891010070002 --index'
adb shell 'grep -n dshpen /userdata/applog/DictPen_20261114_200105.log | tail -20'
```

> 判断成功看应用自己的 `[dshpen] 视图[...]` 日志，**不要看 `miniapp_cli capture`**（本机 capture 出来是彩噪）。
