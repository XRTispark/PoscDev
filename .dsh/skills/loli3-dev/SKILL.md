---
name: loli3-dev
description: 在 Loli3（work/loli3-rewrite/ui，Vue 3 + TypeScript + aiot-vue-cli 的 16 页小程序）里开发页面、构建 .amr、做结构验收并排障。
---

# Loli3 重写工程开发（loli3-dev）

Loli3 是用 `aiot-vue-cli` SDK 重写的纯 falcon + Vue 3 小程序：`work/loli3-rewrite/ui/`（appid `8001687764241399`，version `3.0.0`，quickjs `20200705`）。当前为「计算器 / 桌面 / 设置」三页可用 + 13 个占位页，**0 个 ELF，纯 `.js.bin` 字节码**。

---

## 1. 工程结构与 16 页 app.json

```
work/loli3-rewrite/ui/
├─ package.json          # appid/version/quickjs/single-js-bundle=false/typescript 5.6.3
├─ build-inject.js       # 绕过 cli.js，直接 AppInfo.init + deviceBuild
├─ app_icon.png          # 原包 ios_icon.png
├─ images/               # 14 张桌面图标（另有 desktop/、gallery/ 子目录）
├─ src/
│  ├─ app.js             # App extends $falcon.App，注入 window/process polyfill
│  ├─ base-page.js       # BasePage 生命周期，onShow 调 $root.onShow()
│  ├─ app.json           # 16 页 + 顶层 props + options.style.lessPaths
│  ├─ @types/falcon.d.ts / styles/{app.less,section.less} / utils/store.ts
│  └─ pages/<name>/      # 每页 <name>.vue + <name>.ts + <name>.less
├─ 8001687764241399.3_0_0.amr   # 构建产物（约 147,824 B）
└─ verify_{amr,arch,atoms}.py   # 三个验收脚本
```

`src/app.json`（28 行），`pages` 共 **16 个键**：

| 键 | 页面 | 状态 |
|---|---|---|
| `index` | 计算器（口令解锁入口） | ✅ 已实现（149 atoms） |
| `desktop` | 桌面（14 图标网格） | ✅ 已实现（170 atoms） |
| `settings` | 设置 | ✅ 已实现（185 atoms） |
| `qq / files / chaty / shop / camera / gallery / timetable / tools / remote / ai / bili / music / novel` | 13 个应用页 | 🟡 **占位**（各 3 文件，共 39 文件） |

- 每页路径形如 `"qq": "pages/qq/qq.vue"`，14 个 slug 与 `desktop.ts` 的 `APP_ROUTES` 顺序一致：`qq, files, chaty, shop, camera, gallery, timetable, tools, remote, ai, bili, music, novel, settings`。
- `src/pages/` 实测 **16 目录 × 3 文件 = 48 文件**；占位页 `.ts` 只有 `back()` 与空的 `onShow()`（`mounted` 绑 `backpressed`，`beforeDestroy` 里 `off`）。
- `app.json` 顶层另有 `"props": {}`（必须 `{}`，不能 null/缺省）与 `"options": {"style": {"lessPaths": ["styles"]}}`。
- 占位页替换为真实功能：**直接改同名 `.ts` + `.less` + `.vue`，不用动 `app.json`**，也不用新建目录。

### 关键源码约定（重写时必须遵守）

1. `src/app.js`：`class App extends $falcon.App`，`onLaunch` 里 `$falcon.useDefaultBasePageClass(BasePage)`；`window`/`process.env.NODE_ENV` 用 `globalThis` 注入。
2. 页面三件套：`.vue` 的 `<template>` 只做展示、`<style lang="less" scoped>@import url('qq.less');</style>`；`<script>` 只 `import qq from './qq'; export default qq;`；逻辑与 `defineComponent` 全放 `.ts`。
3. Weex CSS 子集：单类选择器 + flex；避免 `box-shadow`、`border` 简写、`display:none`、`overflow:scroll`、多类选择器。
4. 图片放 `ui/images/`，写 `:src="require('./images/qq2.png')"`（`transform-require` 查 `xlink:href`，静态 `src` 不会被改写）。
5. 每页是独立 JS 上下文：跨页状态只走 `$falcon.jsapi.storage`（key/data 均 string）；`store.ts` 的 `init()` 每次从持久化重读，`BasePage.onShow()` 调 `$root.onShow()`。

---

## 2. 构建

```powershell
$node = 'C:\Users\34784\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe'
$pnpm = 'C:\Users\34784\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\pnpm\dist\pnpm.mjs'

# 1) 备份旧产物（构建失败可能先把 ui/*.amr 删掉再报错）
Copy-Item work\loli3-rewrite\ui\*.amr work\loli3-rewrite\artifacts\pre_build_$(Get-Date -Format 'yyyyMMdd_HHmmss').amr

cd work\loli3-rewrite\ui

# 2) 首次或依赖变动后装依赖（必须）
& $node $pnpm install

# 3) 构建（必须在本目录，不能从仓库根跑）
& $node build-inject.js
```

- **不要跑 `aiot-cli` 原命令**（`package.json` 的 `build`/`package` 即 `aiot-cli -p` / `aiot-cli -c -q -p`）：`vendor/aiot-vue-cli/src/cli.js:7` 顶层 `require('./cli-actions/web')` 会拉起 `webpack-dev-server 2.x → spdy → http-decoder`，在 Node 24 报 `Error: No such module: http_parser`（`process.binding('http_parser')` 已移除）。
- 代替入口是 `build-inject.js`：`AppInfo.init(process.cwd())` 后 `deviceBuild({ compress: true, qjsc: true, pack: true, mock: false })`。
- 本机 Node 实测 **v24.21.0**（不在 PATH，按上面路径显式调用）；`package.json` 的 `packageManager` 写的是 `pnpm@10.12.4`。
- pnpm 必须走 `...\dependencies\pnpm\dist\pnpm.mjs`：`bin\pnpm.cjs` 会 `ERR_MEMORY_ALLOCATION_FAILED`；现机 pnpm 已是 11.28.5。
- **typescript 必须钉 5.6.3**（`devDependencies` 与 `pnpm.overrides` 两处都写；pnpm 10 会忽略 overrides，所以 devDependencies 直写才算数）。装到 7.x 会让 `@rollup/plugin-typescript` 报 `Cannot read properties of undefined (reading 'ES2015')`。
- 成功判据：`exit=0`，输出含 `应用构建成功` / `打包成功` / `deviceBuild return: 0`，耗时约 5–9 秒。
- **产物落盘比进程退出晚 1–3 秒**：紧跟构建就校验要 `Start-Sleep -Seconds 2` 或轮询，否则误判「构建失败」。
- 产物路径在 `ui/` 根：`8001687764241399.3_0_0.amr`（`getAmrPath()`：`appid + '.' + version.replace(/\./g,'_') + '.amr'`）。

---

## 3. manifest 与 props

`manifest.json` 由 `vendor/aiot-vue-cli/src/steps/manifest.js` 的 `generateManifest()`（第 16–69 行）生成，不是手写的：

- 第 53–55 行：`if (appJson.props) { filesInfo.props = appJson.props; }`
- `appJson` 来自 `appInfo.getAppJsonInfo()`；路径在 `vendor/aiot-vue-cli/src/libs/appinfo.js:174`：`path.resolve(path.resolve(this.getAppRoot(), 'src'), 'app.json')`，即 `ui/src/app.json`。

**补 props 的正确做法**：在 `ui/src/app.json` **顶层**加 `"props": {}`。不要改 `node_modules` 副本或 `package.json`（后者只提供 `appName/version/appid/icon/quickjs`）。改完重新 `node build-inject.js`，`props` 与整个 `cert` 同一次构建重算，**不要手工改 cert**。

- 条件 `if (appJson.props)` 对 `{}` 为真、对 `null`/缺省为假 → 必须写 `{}`。
- `manifest.json` 与 `app_icon.png` **不计入 cert**；加 props 不新增文件，条目数/cert 项数不变，只有 manifest 自身大小变化（+13 B）。
- 补齐后 manifest 顶层键恰好 **7 个**：`appName, version, appid, icon, quickjs, props, cert`。
- **缺 `props` 的后果**：`miniapp_cli start` 照常跑，但从桌面点图标进入会黑屏（packages.json 记为 `props=null`）。这是 Loli3 桌面黑屏的根因，P0-B 已修。

---

## 4. 验收（看结构，不看 md5）

```powershell
$env:PYTHONIOENCODING = 'utf-8'
$py = 'C:\Program Files\Thonny\python.exe'   # PATH 上的 python 可能是商店别名
cd work\loli3-rewrite\ui
& $py verify_amr.py     # ZIP/条目数/manifest/cert/每个 js.bin 的 tag
& $py verify_arch.py    # 扫 ELF（应为 0）
& $py verify_atoms.py   # 抽 atom 表，核对中文文案
```

当前交付基线（实测）：
| 指标 | 值 |
|---|---|
| 文件大小 | **147,824 B**（约 144 KB） |
| ZIP 头 / 条目数 | `504b0304` / **34** |
| cert | **32 项全过 / 0 BAD**（`manifest.json`、`app_icon.png` 不计） |
| `.js.bin` / plain `.js` | **18 个**（app + store-fc904ce4 + 16 页）全首字节 0x01 / plain 0 个 |
| ELF | **0 个**（`verify_arch.py`：total uncompressed 170,155 B） |
| manifest | **7 键**：`appName=Loli3`、`version=3.0.0`、`appid=8001687764241399`、`icon=app_icon.png`、`props={}`、`quickjs={version:'20200705',bigNum:false}`、`cert` |

- **整包 md5 不可作验收**：ZIP 时间戳不同、`manifest.json` 中 `cert` 字典键序不同（语义等价），同源码两次构建 md5 必然不同。判据用上表结构项 + `verify_atoms.py` 的 21 个关键字符串全 OK（如 `更改计算器中的解锁口令`、`桌面入口`、`entrySecret`、`desktopEntrySecret`、`unlocked`）。tag 判法：`d[0]==0x01`，atom count 从偏移 1 起按 LEB128 读。

---

## 5. 坑表（全部实测踩过）

| # | 现象 | 根因 / 解法 |
|---|---|---|
| 1 | `aiot-cli` 报 `Error: No such module: http_parser` | Node 24 移除了 `process.binding('http_parser')`；用 `node build-inject.js` |
| 2 | 构建 `exit=1` 且 `ui/*.amr` 消失 | 失败会先删旧产物；**每次构建前先 `Copy-Item` 到 `artifacts/`** |
| 3 | 脚本刚构建完读不到 `.amr` | 落盘延迟 1–3 秒；`Start-Sleep -Seconds 2` 或轮询 |
| 4 | `@rollup/plugin-typescript` 报 `reading 'ES2015'` | typescript 被装成 7.x；钉回 `5.6.3` 重装 |
| 5 | `pnpm.cjs` 报 `ERR_MEMORY_ALLOCATION_FAILED` | 走 `...\pnpm\dist\pnpm.mjs` |
| 6 | 从仓库根执行 `node work/.../build-inject.js` 图片全丢 | 必须在 `ui/` 下执行（图片 hash 依赖 cwd） |
| 7 | rollup 报 `Entry module cannot be external (src/pages/*.vue)` | `app.json` 声明的页缺 `.vue`；报错页名随 `Promise.all` 调度变化，查全部页 |
| 8 | 桌面点图标黑屏、`miniapp_cli start` 正常 | manifest 缺 `props`；在 `src/app.json` 顶层补 `"props": {}` 后重建 |
| 9 | `manifest` 没变（还是 6 键） | 改了 `node_modules` 或 `package.json` 的 props；必须改 `ui/src/app.json` |
| 10 | 构建结果与上次 md5 不同被判失败 | md5 本就不稳定；改看 34 条目 / cert 32 / 18 个 0x01 / appName |
| 11 | `python` 弹商店或报错 | 用 `C:\Program Files\Thonny\python.exe` 或 `py -3`；中文乱码加 `PYTHONIOENCODING=utf-8` |
| 12 | 页面点进去空白 / 返回键失效 | 占位页 `mounted` 里 `this.$page.$npage.setSupportBack(true)` 与 `on('backpressed', this.back)` 成对，`beforeDestroy` 里 `off` |

---

## 6. 当前状态：P0-D 与 P0-C

| 项 | 状态（据 `docs/接力开发交接文档.md` §七） |
|---|---|
| P0-A 解除构建阻塞 | ✅ 13 个占位页补齐（39 文件，提交 `a26a014`），构建 `exit=0` |
| P0-B 补 manifest `props` | ✅ 12-11 21:19 加 `"props": {}` 后重建，manifest 6→7 键（提交 `945a003`） |
| **P0-D 源码入库** | 🟢 **基本完成**：39 文件已随 `a26a014` 入库。**剩余**：干净 clone 跑 `node build-inject.js`，确认不依赖本地残留物即产出结构等价包（不比 md5） |
| **P0-C 实机安装验证** | ⬜ **阻塞（设备离线，`adb devices` 空）**：连接后按 §3.6 安装启动，验证「计算器 → 口令 → 桌面 → 设置」全链路无黑屏并用 `captureFB` 留证 |

真机验证命令（必须带 `LD_LIBRARY_PATH`）：

```bash
adb push 8001687764241399.3_0_0.amr /tmp/
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/8001687764241399.3_0_0.amr"
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli start 8001687764241399 index"
```

调试要点：`console.log` 不进日志（用 `console.warn/error`）；`miniapp_cli start` 在应用已运行时不重载，要 uninstall → install；抓屏用 `captureFB`；`miniapp_cli install` 后建议 `killall miniapp` 让桌面重新登记 `props`。

### 13 个占位页的后续实现顺序（§7.1，依赖从轻到重）

`timetable`（storage）→ `tools`（纯本地）→ `novel`（http+storage）→ `music`（http+storage）→ `chaty`（http）→ `ai`（http）→ `bili`（http+取流）→ `shop`（http）→ `remote`（http）→ `qq`（http）→ `files`（`bridge.Files`）→ `camera`（`bridge.Shell/Camera`）→ `gallery`（`bridge.Files`）。

前 10 个纯 JS 可做；后 3 个需 bridge/原生库（`-M bridge` + `libjsapi_bridge.so`，包体约 +9.4 MB），是否接入是 P1-1 的设计决策。占位页替换直接把同名三件套换成真实实现，不用改 `app.json`。
