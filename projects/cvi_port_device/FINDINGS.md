# 设备端 amr 移植工具 — 可行性与结论

> 时间：2026-11-13　设备 S6P（CVI cv182x / ARMv7 / Buildroot）　appid `8001793132491307`
> 全部结论均来自真机实测。

## 一、已攻克的技术障碍（都验证过）

| # | 障碍 | 现象 | 解法（已验证） |
|---|---|---|---|
| 1 | `app.js.bin` 必须是字节码 | 明文 JS → `SyntaxError: invalid version (47 expected=1)` | 用设备自带 libquickjs 编译 |
| 2 | 上游 qjsc 版本不符 | 产出 version=2 → `invalid version (2 expected=1)` | 不用 vendor qjsc |
| 3 | 仅改首字节无效 | 改 0x02→0x01 → `invalid atom index (pos=...)` | 必须真编译 |
| 4 | 设备无编译器 | 无 gcc/cc/ld | 用 `projects/browser-miniapp/tools/qjsc_mod`（ARM32，5.8KB，已编译好） |
| 5 | 模块化加载 | 单文件 `app.js.bin` 不渲染 | 拆成 `app.js.bin` / `base-page-*.js.bin` / `index.js.bin` |
| 6 | 框架三件套 | 页面不创建 | `App.meta` + `$falcon.__AppClazz` + `$falcon.__loadModuleDefault` |
| 7 | 页面契约 | `$currentPageId of undefined` | default 导出 **Page 子类**，`onLoad` 里 `setRootComponent(组件)` |
| 8 | 组件元信息 | 黑屏 | `_compiled` / `_scopeId` / `style` / `__file` 缺一不可 |
| 9 | render 写法 | 黑屏 | 独立函数，首行 `var _vm = this`，用 `_vm._self._c` |
| 10 | 跨模块共享 | `ReferenceError: BasePage is not defined` | 通过 `globalThis.__BasePage` 桥接（module 间 import 不可靠） |

**当前状态：界面已正常渲染**（可见「CVI 移植工具」「重新扫描」「发现 0 个 amr 包」）。

## 二、致命阻塞：运行时没有任何 shell / 文件系统能力

真机枚举 `$falcon` 全部 31 个键的结果：

```
eventMap, _uniqueId, util, _pageMap, _modules, _serviceMap,
App, Page, __NAVIGATOR, __JSAPI, jsapi, env,
navTo, closeApp, closePageByName, closePageById, $workspace, $d...
```

`$falcon.jsapi` 只有 **16 个**，且全部属于两类：

| 类别 | 方法 |
|---|---|
| `http` | `request`, `downloadFile`, `downloadFileNoCache`, `downloadAndUnzip` |
| `storage` | `getStorage`, `setStorage`, `getStorageInfo`, `getGlobalStorage`, `clearStorage`, ... |

**没有**：shell / exec / 文件读 / 文件写 / 目录列表 / 进程调用。

其他关键否定结果：

- `typeof bridge === 'undefined'`
- `typeof require === 'undefined'`

## 三、这意味着什么

移植 amr 必须做四件设备侧动作，全部不可用：

| 移植步骤 | 需要的设备能力 | 实际 |
|---|---|---|
| 扫描设备上的 .amr | 列目录 | ❌ 无 |
| 读取包内 manifest | 读文件 / 解压 | ❌ 无 |
| 替换 .so 后重新打包 | 写文件 / zip | ❌ 无 |
| 安装输出包 | 执行 `miniapp_cli` | ❌ 无 |

`downloadAndUnzip` 只能从 **http URL** 下载并解压，不能操作本地文件，无法替代。

### 为什么 loli 能调 shell

loli 的 `app.js.bin` 里确实有 `require` 和 `Shell`，但它走的是**官方签名/特权通道**：只有应用商店下发的应用才被授予 `bridge`。
自装包（我们这种 `miniapp_cli install` 的）运行时 `bridge` 不存在。

## 四、结论与可选路线

**「在词典笔上直接跑移植工具」这条路，受限于设备运行时权限，当前不可实现。**
不是代码问题——移植逻辑本身已经写完并本地验证通过（ZIP 生成器经 Python zipfile 校验、CRC/MD5 与标准值一致）。

可行的三条替代路线：

### 路线 A（推荐）：设备端「体检」+ PC 端「执行」
- 设备端只读可公开信息（`unzip -p` 不可用，但 **manifest 可用 http 上传**，或用户手动选包）
- 实际重打包在 PC 完成（现有 `cvi_port_tool` 已经能用）

### 路线 B：利用 `downloadAndUnzip` 做「云端移植」
- 设备把包上传到 PC/服务器（`http.request`）
- 服务端移植后返回下载地址
- 设备用 `downloadAndUnzip` 取回并提示用户安装
- 这是**唯一能在设备端闭环**的形态

### 路线 C：申请特权
- 若能把应用伪装成商店应用（需要官方签名），才能拿到 `bridge`
- 涉及签名证书，不可行

## 五、产出物

已实现且可复用的资产：

| 文件 | 说明 |
|---|---|
| `src/port_core.js` | 扫描/体检/解包/换 so/改 manifest/校验 的完整逻辑 |
| `src/zip_writer.js` | 纯 JS ZIP 生成器（含 CRC32、base64、分块读） |
| `src/index_page.js` | 已在真机渲染成功的页面（三视图 UI） |
| `src/base_page_es5.js` | 与设备契约一致的 BasePage |
| `src/app_entry_es5.js` | 三件套入口 |
| `build.py` | 设备端编译 + 打包（产出 tag=0x01） |
| `compile_qjs.py` | 调 qjsc_mod 在设备上编译字节码 |

## 六、设备上踩过的坑（供后续参考）

1. `console.log` 不进日志，只有 `console.warn` / `console.error` 进。
2. `miniapp_cli capture` 拍的是桌面/空白；应用画面要用 `captureFB`。
3. 屏幕会息屏，需 `echo 0 > /sys/devices/platform/a088000.cvifb/graphics/fb0/blank`。
4. `miniapp_cli start` 在应用已运行时不会重新加载，必须 uninstall → install。
5. 日志会被轮转，测试前先 `: > /userdata/applog/YD_PEN_APP.log`。
6. `miniapp_cli capture` 偶发挂死，会拖垮主进程，需 `pkill -9 miniapp_cli`。
7. 设备 adb 需认证：`adb shell auth`，密码 `125493`。
