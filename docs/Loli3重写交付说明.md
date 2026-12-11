# Loli 3.0 重写交付说明（计算器 / 桌面 / 设置页）

> 完成时间：2026-11-15
> 目标：用 `https://github.com/penosext/aiot-vue-cli` SDK，把 Framelab 架构的
> 「计算器 / 桌面启动器」包 `releases/x7p/8001687764241362.0_5_63.amr` 的
> 计算器 / 桌面 / 设置三页重写为**纯 falcon + Vue 的 S6P 兼容 miniapp**，
> 在 Windows 上构建出合法 `.amr` 并验证。

---

## 一、交付物

| 项 | 值 |
|---|---|
| 产物 | `E:\A CODING\LoliCVi\work\loli3-rewrite\ui\8001687764241399.3_0_0.amr` |
| 大小 | 129,676 B（126.64 KB） |
| MD5 | `a3d50ccf0f387e1e9f23ecbe710a76cd` |
| SHA256 | `20d7edf8490786674f552c611afd727bedc577fd9fc1d3d86ecc593b05b2931f` |
| appName / version / appid | `Loli3` / `3.0.0` / `8001687764241399`（新 appid，避开原包 `...1362`） |
| quickjs | `{version:"20200705", bigNum:false}` |
| 工程根 | `E:\A CODING\LoliCVi\work\loli3-rewrite\ui\` |
| 构建方式 | `node build-inject.js`（绕过 cli.js 的 dev-server 依赖） |

**这是本次「步骤 2」的最终产物**：一个不含任何 AArch64 原生二进制、只有
tag=1 QuickJS 字节码 + PNG 图标的 S6P/ARM32 兼容包。

---

## 二、为什么是「重写」而不是「移植」

原包 `8001687764241362.0_5_63.amr` 是 Framelab 架构：页面由 JS 手工构建
display list 交给 `loli-frame-lab`（静态 AArch64 PIE、内嵌 SDL2、硬编码
`/dev/dri/card0` + KMSDRM）绘制，5 个原生二进制全是 ELF64 AArch64。
而 S6P 是 armv7l / framebuffer / 无 DRM / 无 EGL-GLES，**直接移植 0%**。

`penosext/miniapp` + `aiot-vue-cli` 走的是设备自带的 falcon DOM/Vue 渲染，
与 Framelab 是并行架构。因此路径是「用设备原生 SDK 重写同等功能」，
不是「把字节码翻译成 ARM32」。本交付即为该重写路线的**第一版可运行骨架**。

关键推翻结论（见 `docs/penosext工具链评估与S6P构建可行性.md` 第八节）：
`tag=0x01` 不是私有/定制 QuickJS 格式，而是官方 `aiot-vue-cli` 内置
`qjsc20200705.exe -m` 的标准产物；纯 JS 应用**在 Windows 上即可构建**，
不需要 Linux 交叉编译器（只有自定义原生 `.so` 才需要）。

---

## 三、三页功能对照

### 1. `index` —— 计算器（伪装的解锁入口）
- 四则运算表达式状态机（`/(\d+\.?\d*|[+\-*/])/g` 切词逐项累计，**不用 eval**）。
- **数字口令解锁**：输入 1–12 位数字后按 `=`，若等于 `entrySecret` 则
  `store.set('unlocked','1')` 并 `$falcon.navTo('desktop')`；口令为空时按数字
  `=` 直接进入桌面（首次使用）；口令错误显示「口令错误」。
- `设置` 按钮：已解锁或未设口令时 `$falcon.navTo('settings')`。
- 复刻原包文案：`更改计算器中的解锁口令`、`桌面入口`、`隐藏桌面并清除当前算式`。

### 2. `desktop` —— 14 图标桌面
- 图标复用原包 `assets/runtime/assets/desktop/` 的 14 张 PNG，标签顺序对齐
  原包 `atoms.json:2998-3024`：笔上 QQ / 文件管理 / Chaty / 应用商店 / 相机 /
  相册 / 课程表 / 工具箱 / CC 远程 / 笔上 AI / 哔哩 / 音乐 / 小说 / 系统设置。
- 点「系统设置」→ `settings`；其余 13 个给出「尚未移植」提示（明确标注范围）。
- 「回到计算器」= 原包 `loliLock`：`unlocked=0` 并回 `index`。
- 网格用 `flex-wrap:wrap`，纯 Weex CSS 子集。

### 3. `settings` —— 设置页
- `桌面入口`：`<input type="number" v-model>` + 保存 / 清除口令，
  `/^\d{1,12}$/` 校验，同时写 `entrySecret` 与 `desktopEntrySecret`。
- `强调色`：月光灰 / 暖砂 / 淡紫三主题（THEMES 表，切换即换 bg/card/text/accent）。
- `界面字体`：Noto Sans / 经典字体（驱动 `fontSize()` 20/22）。
- `动画效果`（开/关）、`桌面方向`（竖/横）、`账户`、`设备` 分组，
  文案取自原包 `atoms.json:9340-9409 / 9690-9693`。
- back 键经 `this.$page.$npage.on('backpressed', ...)` 返回桌面。

### 持久化
`src/utils/store.ts` 只走 `$falcon.jsapi.storage`（key/data 均为 string）。
**每个页面是独立 JS 上下文，模块级 CACHE 不共享**，故 `init()` 每次都从
持久化重读，并在 `onShow()`（BasePage 会调 `$root.onShow()`）里重新同步，
保证设置页的改动能被其它页立刻看到。全部 `then/catch`，无顶层 await，
兼容设备 QuickJS。

---

## 四、工程结构与关键约束

```
work/loli3-rewrite/ui/
├─ package.json          # name/appid/version/quickjs/devDeps（typescript 钉 5.6.3）
├─ app_icon.png          # 原包 ios_icon.png
├─ build-inject.js       # AppInfo.init + deviceBuild({compress,qjsc,pack})
├─ images/               # 14 张桌面图标（require('./images/x.png') 从 ui 根解析）
├─ src/
│  ├─ app.js             # App extends $falcon.App，注入 window/process polyfill
│  ├─ base-page.js       # BasePage 生命周期，onShow 调 $root.onShow()
│  ├─ app.json           # 3 页：index / desktop / settings
│  ├─ @types/falcon.d.ts
│  ├─ styles/section.less
│  ├─ utils/store.ts     # 持久化 + 三主题 + 字号
│  └─ pages/{index,desktop,settings}/{*.vue,*.ts,*.less}
└─ verify_amr.py / verify_arch.py / verify_atoms.py
```

必须遵守的构建约定（实测踩过的坑）：
1. **`aiot-vue-cli` 用 `file:../../../vendor/penosext-aiot-vue-cli`**（ui 在
   `work/loli3-rewrite/ui`，`../../..` 才到 workspace 根）。
2. **typescript 必须钉 `5.6.3`**：pnpm 自动装 7.0.2 会让
   `@rollup/plugin-typescript` 报 `Cannot read properties of undefined (reading 'ES2015')`。
   （pnpm 10 忽略 `package.json` 的 `pnpm.overrides`，靠 devDependencies 直写生效。）
3. **不能跑 `aiot-cli` 原命令**：`cli.js` 顶层 `require('./cli-actions/web')` 经
   webpack-dev-server 2.x → spdy → http-deceiver 用了 Node 24 已移除的
   `process.binding('http_parser')`，报 `Error: No such module: http_parser`。
   改用 `build-inject.js` 直接调 `deviceBuild`。
4. **图片**：放 `ui/images/`，模板写 `:src="require('./images/x.png')"`。
   `transform-require` 对 `<image>` 查的是 `xlink:href`，静态 `src` 不会被改写。
5. **Weex CSS 子集**：只用单类选择器 + flex；避免 `box-shadow` / `border` 简写 /
   `display:none` / `overflow:scroll` / 多类选择器（会告警，虽不阻断）。
6. 运行前把 node 加进 PATH：`C:\Users\34784\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin`。

---

## 五、验证结果（全部通过）

| 检查 | 结果 |
|---|---|
| ZIP 头 | `504b0304`（标准 ZIP） |
| 条目数 | 21 |
| manifest 字段 | `appName/version/appid/icon/quickjs` 齐全，与 proven PenTool 及真实 CVI/X7P 包结构一致 |
| cert 校验 | **19 OK / 0 BAD**（`app_icon.png`/`manifest.json` 不计入 cert，与工具链行为一致） |
| `.js.bin` | 5 个（app / index / desktop / settings / store-a4e1f5b1），**全部 tag=0x01** |
| plain `.js` | 0 个（qjsc 已清理中间文件） |
| ELF 二进制 | **0 个**（无关架构依赖，ARM32 友好） |
| 字节码原子 | index 149 / desktop 158 / settings 185 / store 60 / app 67；中文文案全部保留 |
| 关键字符串 | 21 项全 OK（`更改计算器中的解锁口令`、`入口口令已更新`、`口令需为 1–12 位数字`、`隐藏桌面并清除当前算式`、`回到计算器`、`entrySecret`/`desktopEntrySecret`/`unlocked` 等） |
| 页表 | `app.js.bin` 原子含 `pages/index/index.vue` / `pages/desktop/desktop.vue` / `pages/settings/settings.vue` |
| 设备字节码一致性 | 真实 CVI 包 `loli_cvi_v1.12.113_fixed.amr` 的 `.js.bin` 同为 **tag=0x01** → 输出与设备 QuickJS 兼容 |

验证脚本：`verify_amr.py`（ZIP/manifest/cert/tag）、`verify_arch.py`（ELF 扫描）、
`verify_atoms.py`（原子表 + 中文文案存在性），路径已指向本产物。

> 说明：`cvi_port_tool_v2.amr` 的 `app.js.bin` 是 `tag=0x2f`（纯 JS 源码
> `// ====`，未走 qjsc），属于另一类包，不影响本结论。

---

## 六、仍未完成 / 范围边界

1. **实机安装未做**：`E:\A DL\adb.exe devices` 当前无设备连接。
   连接后可按 `docs/设备接入说明.md` 验证：
   ```bash
   adb push 8001687764241399.3_0_0.amr /tmp/
   adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/8001687764241399.3_0_0.amr"
   adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli start 8001687764241399 --index"
   ```
   注意 `/tmp` 是 175M tmpfs、包仅 127KB，足够。
2. **13 个桌面应用是占位**：只有「系统设置」可导航，其余点击显示「尚未移植」。
   这是「重写三页」任务范围，QQ / 哔哩 / 音乐 / 小说 / 文件 / 相机 / AI 等
   需要各自页面 + 后端 API，属于后续工作。
3. **账户 / 设备分组是静态文案**：未接 `.loliyc.com` 鉴权、WiFi/蓝牙/音量等
   系统能力（原包走 framelab 原生 + loliqq_core），重写版刻意不依赖原生模块。
4. 未编任何原生 `.so`（本包也不需要）——若将来要接系统级 API，才需
   Linux + `armv7-eabihf` 工具链补编 ARM32 原生库。

---

## 七、结论

**「步骤 2」已完成到可交付状态**：用 `aiot-vue-cli` SDK 重写了
计算器 / 桌面 / 设置三页，在 Windows 上构建出 129,676 B 的合法 `.amr`，
19/19 cert 通过、5 个 tag=1 字节码、0 个 ELF、全部原包关键文案保留，
结构与真实 CVI 包一致。它是 S6P 上 Framelab 桌面启动器的**首个可运行纯 JS 骨架**，
后续可在此基础上逐页补齐 13 个应用。
