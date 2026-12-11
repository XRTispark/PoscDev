# penosext/miniapp 工具链评估与 S6P 构建可行性

> 评估时间：2026-11-13（**2026-11-14 有重大更新，见第八节**）
> 仓库：https://github.com/penosext/miniapp （GPLv3，作者 Langning Chen）
> 样本：`releases/x7p/8001687764241362.0_5_63.amr`（Framelab 架构「计算器」）

> ⚠️ **更新摘要（2026-11-14）**：以下三处初版结论已被实测推翻，请务必阅读第八节：
> 1. 「设备端定制 QuickJS / tag=1 是私有格式」——**错误**，tag=1 是官方 `aiot-vue-cli` 内置 qjsc 的标准产物。
> 2. 「本机 node/pnpm 缺失」——**错误**，DSH 自带 Node v24.21.0 + pnpm 10.12.4。
> 3. 「❌ Windows 原生不可行」——**对自定义原生 .so 成立，但对纯 JS 应用不成立**：已在 Windows 上完整跑通 `aiot-cli -c -q -p` 并产出合法 .amr。

---

## 一、结论

**该仓库不是 Framelab 的编译器，而是一套绕开 Framelab、用 Vue + 原生 SDK 重写同类应用的完整工具链，且官方支持 S6P。**

它把「移植计算器包到 S6P」的问题从「能不能移植」改写成「要不要重写」，并把重写成本压到可控范围。

| 方案 | 可行性 | 说明 |
|---|---|---|
| 原包直接装 S6P | **0%** | AArch64 二进制在 ARMv7 上无法执行；已实测 Permission denied，无 qemu/binfmt |
| 换 `.so` 移植 | **0%** | 缺 Framelab/labcores 的 ARM32 实现 |
| 反编译字节码还原源码 | **5%** | tag=1 是官方 qjsc 产物（见第八节），但仍无官方反编译器，强改 tag 会段错误或静默丢原子 |
| 用本仓库 SDK 重写 | **75%** | 工具链/依赖/CI 全现成，只差业务实现 |
| 完整复刻全功能 | **40%** | QQ/B站/AI 需从零做，但架构无阻断 |

---

## 二、仓库结构与关键组件

```
penosext-miniapp/
├── ui/                     Vue 3 + TS 前端，13 个页面
│   ├── package.json        appid 8001749644971193 / PenTool v1.2.11
│   ├── src/app.js          extends $falcon.App
│   ├── src/base-page.js    extends $falcon.Page（PageRes）
│   ├── src/app.json        页面路由表
│   └── src/pages/*/        每个页面 .vue + .ts + .less
├── jsapi/                  C++17 原生库 libjsapi_langningchen.so
│   ├── CMakeLists.txt      交叉编译配置（CROSS_TOOLCHAIN_PREFIX）
│   ├── iot-miniapp-sdk/    完整 SDK 头文件 + 源码
│   └── src/                AI / IME / ScanInput / Shell / Update / Database / Fetch
├── tools/build.sh          构建编排
├── tools/getVersionInfo.sh 从设备拉 curl/sqlite 版本与头文件
└── .github/workflows/      build_for_{S6P,x7,x5,a6p,p5}.yml
```

**关键事实：整个仓库 `framelab` 出现 0 次。** 页面全部走 `$falcon.Page`，渲染由设备自带 falcon 引擎负责，不需要自绘 canvas。

---

## 三、S6P 构建链验证结果

`build_for_S6P.yml` 引用的两个远端资源已实际下载并核验：

| 资源 | 大小 | 状态 |
|---|---:|---|
| `armv7-eabihf--glibc--stable-2018.11-1.tar.bz2` | 70,365,206 B | ✅ 已下载 |
| `S6PversionInfo.tar.gz` | 741,045 B | ✅ 已下载并解压 |

### S6P 依赖包与设备匹配性

| 项 | versionInfo 包 | 你的 S6P 设备 | 结论 |
|---|---|---|---|
| libcurl 版本 | 7.77.0 | `libcurl.so.4.7.0` → `libcurl/7.77.0` | ✅ 完全一致 |
| libcurl 架构 | ELF32 ARM (`class=1, machine=0x28`) | armv7l | ✅ 匹配 |
| libsqlite3 架构 | ELF32 ARM (`class=1, machine=0x28`) | `libsqlite3.so.0.8.6` | ✅ 匹配 |
| curl 头文件版本宏 | `LIBCURL_VERSION "7.77.0"` | — | ✅ 一致 |

### 交叉编译器宿主格式

```
bin/arm-buildroot-linux-gnueabihf-gcc  →  17 字节符号链接
bin/arm-buildroot-linux-gnueabihf-gcc.br_real
  magic = ELF, class=2 (64-bit), machine=0x3e (x86-64)
  PT_INTERP = /lib64/ld-linux-x86-64.so.2
```

**结论：工具链是 Linux x86-64 宿主程序，不能在 Windows 原生运行。**

---

## 四、本机环境限制（实测）

| 项 | 状态 |
|---|---|
| WSL | ❌ 组件未启用（`wsl.exe` 存在但未安装发行版） |
| Docker | ❌ 未安装 |
| Hyper-V 虚拟化 | ❌ `HypervisorPresent = False` |
| Git Bash | ❌ 未安装 |
| cmake / make / iconv | ❌ 缺失 |
| node / pnpm | ✅ **DSH 自带**（见第八节）：`node v24.21.0`、`pnpm 10.12.4` |
| 管理员权限 | ❌ 非管理员，无法启用 WSL 功能 |
| 磁盘可用 | C: 32.4 GB，E: 147 GB |
| **设备侧编译器** | ❌ 无 gcc/cc/make/cmake/python3 |
| **设备侧空间** | `/tmp` 156.6M 可用，`/userdisk` **7.2 GB 可用** |

> 注：`docs/设备接入说明.md` 记录「`/userdisk` 只剩 287M」，现已回升到 7.2G 可用。

---

## 五、落地路径建议

### 路径 1：WSL2（推荐，需管理员操作一次）

```powershell
# 管理员 PowerShell
wsl --install -d Ubuntu-22.04
```

装好后在 WSL 内：
```bash
sudo apt update && sudo apt install -y cmake make gcc g++ iconv nodejs npm
npm i -g pnpm@latest-10

cd /mnt/e/A\ CODING/LoliCVi/vendor/penosext-miniapp
mkdir -p jsapi/toolchains
cp -r /mnt/e/A\ CODING/LoliCVi/vendor/penosext-toolchain/armv7-eabihf--glibc--stable-2018.11-1 jsapi/toolchains/
cp -r /mnt/e/A\ CODING/LoliCVi/vendor/penosext-versioninfo/extracted/* jsapi/
pnpm -C ui install
./tools/build.sh -a
```

### 路径 2：远程 Linux / GitHub Actions

仓库自带 `build_for_S6P.yml`，可直接 fork 后触发 workflow，从 artifact 下载 `.amr`，**完全不需要本地 Linux**。这是最省事的验证方式。

### 路径 3：云主机

任意 x86-64 Linux（含 2G 内存即可）。

### ✅ 路径 4：Windows 原生（**仅纯 JS 应用，已实测跑通**）

见第八节。交叉编译器仍是 Linux ELF 宿主程序、Windows 跑不了；但 `aiot-vue-cli` 是 Node 程序且自带 `win32/qjsc20200705.exe`，所以**不依赖自定义原生 .so 的应用可以在 Windows 上完整构建出 .amr**。只有当你需要编译 `libjsapi_langningchen.so` 这类自定义原生库时才必须上 Linux 用 ARM 工具链。

---

## 六、重写路线的工作量拆分

若走「用本 SDK 重写计算器包功能」路线，按模块估算：

| 模块 | 难度 | 说明 |
|---|---|---|
| 计算器本体（科学计算） | ⭐ | 纯 JS，零成本 |
| 桌面启动器 + 14 个入口 | ⭐⭐ | Vue 页面 + 路由 |
| 设置面板（WiFi/蓝牙/音量/亮度/旋转） | ⭐⭐ | `$falcon.jsapi` + Shell 模块 |
| 文件管理（回收站/AMR 安装/重命名） | ⭐⭐⭐ | 可参照 `fileManager.ts`（27KB） |
| 软键盘 / IME | ⭐⭐ | 仓库自带独立实现（rawdict + sqlite），**不依赖 Rime/Spell** |
| AI 助手（卡西） | ⭐⭐⭐ | 需对接 `ai.loliyc.com/v1` 或自建网关 |
| QQ（NapCat 网关） | ⭐⭐⭐⭐ | 需实现 WS 协议、消息渲染、图片上传 |
| B 站（登录/播放/弹幕） | ⭐⭐⭐⭐ | API 全量对接 + 视频渲染 |
| **Framelab canvas 渲染层** | — | **完全不需要**，用 Vue DOM 布局替代 |

---

## 七、重要提醒

1. **本工具链不能把 `8001687764241362.0_5_63.amr` 转成 ARM32**。它吃 Vue/TS 源码，不吃字节码。
2. 计算器包**已装在设备上但从未运行**（`data/` 为空，`packages.json` 无记录），其原生库仍是 AArch64，安装器只做重命名+校验，不做架构转换。
3. `cvi_port.py` 的 `analyze_amr` 只扫 `libs/*.so`，**漏检 `assets/runtime/loli-frame-lab`（4.2MB AArch64 PIE）与 `loli-frame-gpu`**，会对这类包误报「可移植」。

---

## 八、2026-11-14 更新：aiot-vue-cli 与 Windows 原生构建实测

### 8.1 新增输入

用户给出第二个仓库：`https://github.com/penosext/aiot-vue-cli`，克隆到
`E:\A CODING\LoliCVi\vendor\penosext-aiot-vue-cli`。

`package.json`: `name=aiot-vue-cli`, `version=1.0.32`, `bin.aiot-cli = ./src/cli.js`，
`main = ./src/index.js`。它是 `miniapp/ui` 的 `devDependency`，即真正的打包器。

**`build_for_S6P.yml` 里那 6 条 sed 补丁已全部预置在此 fork 中**，开箱即用：

| 文件 | 行 | 内容 |
|---|---|---|
| `src/libs/rollup.config.js` | 48 | `const replaceValues = { 'defineComponent': '' }` |
| `src/libs/rollup.config.js` | 70 | `commonjs(),require('@rollup/plugin-typescript')(),` |
| `web-loaders/falcon-vue-loader/lib/parser.js` | 16 | `output = compiler.parse(content, { pad: 'line' }).descriptor` |
| `cli-libs/index.js` | — | `"vue-template-compiler": require('@vue/compiler-sfc')` |
| `src/libs/parser.js` | 17 | `output = compiler.parse(content, { pad: true }).descriptor` |
| `web-loaders/falcon-vue-loader/lib/template-compiler/index.js` | 32 | `: compiler.compileTemplate` |

=> 不需要再手工打补丁，也不需要 fork 后改 CI。

### 8.2 tag=0x01 的真相（推翻此前「定制 QuickJS」判断）

`cli-libs/aiot-qjsc-tool/assets/bin/win32/qjsc20200705.exe`（3,033,818 B）是构建用的
QuickJS 编译器，随包附带 `libgcc_s_dw2-1.dll`、`pthreadGC-3.dll`。

`src/steps/qjsc.js`: `qjs_ver = qjsOptions.version || '20200705'`、`bigNum || false`，
对每个 `.js` 调 `compileJs(inputFile, outputFile, {version, bigNum, module:true, internal})`，
成功后删除原 `.js`。

`cli-libs/aiot-qjsc-tool/libs/qjsc.js`: `compileJs` 执行
`qjsc -N <cname> -o <file>.c -c`，module 加 `-m`、internal 每项加 `-M <item>`，
再用 `convertCppToJsBin` 从 `const uint8_t <cname>[N] = {...}` 正则抽出 16 进制写入 `.js.bin`。

**实测**：直接运行内置 `qjsc20200705.exe -m`，产物就是 **tag=0x01**
（`qjsc_probe.js.bin` 96 B，头 `01 04 1a 71 6a 73 63 5f 70 72 6f 62 65 2e 6a 73`）。

**结论**：tag=1 是 `aiot-vue-cli` 内置 qjsc（基于 2020-07-05 版 QuickJS）的标准字节码格式。
此前 `tools/analyze/bc_portability.py` 用 `vendor/quickjs-win64` 的标准 `libquickjs.dll`
（期望 tag=2）作参照，得出「设备端定制 QuickJS」的结论，**参照物选错了**。
X7P 与 CVI 的 `app.js.bin` md5 完全相同这一事实也因此有了正解：两边都是同一套
aiot 工具链产物，设备 falcon 运行时原生支持 tag=1，**字节码从来不是移植障碍**。

同时说明：计算器 `.amr` 本身就是用这套 `aiot-vue-cli`（或其同源 qjsc）产出的。

### 8.3 Windows 原生构建：决定性实测（成功）

环境（DSH 自带，无需另装）：
- node `C:\Users\34784\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin\node.exe` → **v24.21.0**
- pnpm `C:\Users\34784\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\pnpm\bin\pnpm.cjs` → **10.12.4**
- 镜像 `https://registry.npmmirror.com`（HEAD 200）

工作区：`E:\A CODING\LoliCVi\work\penosext-build\ui`（复制 `miniapp/ui`，
`devDependencies.aiot-vue-cli` 改为 `file:../../../vendor/penosext-aiot-vue-cli`）。

**三个必须处理的坑**（均已解决，脚本留在工作区）：

1. **本地 fork 相对路径**：`ui` 在 `work/penosext-build/ui`，要用 `../../../vendor/...`，
   用 `../../vendor/...` 会报 `ERR_PNPM_LINKED_PKG_DIR_NOT_FOUND`。
2. **`cli.js` 在 Node 24 上启动即崩**：顶层无条件
   `require('./cli-actions/web')` → webpack-dev-server 2.x → spdy →
   `http-deceiver@1.2.7` 的 `process.binding('http_parser')`（Node 12 已移除）。
   报 `Error: No such module: http_parser`。
   **绕法**：`build` 命令不需要 dev-server，写 `build-inject.js` 直接调
   `require('aiot-vue-cli/src/libs/appinfo').init(cwd)` +
   `require('aiot-vue-cli/src/cli-actions/build')({compress:true,qjsc:true,pack:true,mock:false})`。
3. **`@rollup/plugin-typescript@12` 与 pnpm 自动装上的 `typescript@7.0.2` 不兼容**：
   TS7 原生版 `require('typescript')` 只暴露 `version`，无 `ModuleKind`，
   报 `TypeError: Cannot read properties of undefined (reading 'ES2015')`
   （`plugin-typescript/dist/cjs/index.js:552`）。
   **修法**：`package.json` 加 `devDependencies.typescript = "5.6.3"` +
   `pnpm.overrides.typescript = "5.6.3"`，删 `pnpm-lock.yaml` 重装。

**构建结果**：

```
应用构建成功,目录: ...\work\penosext-build\ui\.falcon_
打包成功,路径: ...\work\penosext-build\ui\8001749644971193.1_2_11.amr
deviceBuild return: 0
EXIT: 0
```

（构建期大量 `[33mERROR/WARNING` 是 `falcon-styler` 对 Weex CSS 子集的校验告警——
`box-shadow`/`border`/`display:none` 等不支持，属警告，不阻断构建。
`未找到以下模块... langningchen` 是原生模块未编 .so，符合预期。）

**产物验证**（`work/penosext-build/ui/verify_amr.py`）：

| 项 | 结果 |
|---|---|
| 大小 / ZIP 头 | 104,816 B / `504b0304` 合法 |
| 条目数 | 52 |
| manifest | `appName=PenTool`, `version=1.2.11`, `appid=8001749644971193`, `icon=app_icon.png`, `quickjs={version:"20200705",bigNum:false}` |
| cert | **50/50 size+MD5 校验通过** |
| `.js.bin` | **20 个，全部 tag=0x01，0 个 plain `.js`** |
| 格式对照 | `app.js.bin` 头 `01 5c 0c app.js 02 65 02 6f 02 74 02 73 0e 24 66` 与计算器包 `01 ed 01 0c app.js 24` 原子表结构一致 |
| **ELF 二进制** | **0 个**（`verify_arch.py` 全包扫描）——纯 JS 包，不含任何 AArch64 原生库，架构无关 |

**结论**：**纯 JS 的 S6P 应用可以在 Windows 上零 Linux 依赖完整构建出合法 .amr
（含 qjsc 预编译字节码与 manifest cert）**。上一节「路径 4 不可行」只对
「需要交叉编译自定义原生 .so」的场景成立。

### 8.4 「设备 PenTool 是纯 .js 源码」疑点的解释

设备 `8001749644971193`（PenTool「元素周期表」v1.2.0）安装目录里 `app.js` 头为
`// Copyright (C) 2025 Langning Chen` 纯文本，manifest cert 列 `.js` 而非 `.js.bin`。

但 `ui/package.json` 的 `package` 脚本是 `aiot-cli -c -q -p`（理论应出 .bin）。
最合理解释：**设备里那个 1.2.0 是用 `aiot-cli -p`（不带 -q）构建的**，或设备侧
安装器对源码包做了保留处理；而仓库当前 1.2.11 的 `build` 脚本正是 `aiot-cli -p`。
即 `-q` 是可选开关，同一套工具链两种产物都合法。此点不影响构建链结论。

### 8.5 对移植主线的最终影响

| 原判断 | 更正后 |
|---|---|
| 字节码是定制格式、跨架构有风险 | **零风险**，tag=1 双方通吃，同一 qjsc |
| 必须上 Linux/WSL 才能构建 | **纯 JS 应用 Windows 即可**；仅自定义原生 .so 需 ARM 工具链 |
| 用 penosext SDK 重写 75% | 维持，但**构建门槛大幅降低**：现在可以本机迭代、直接出 .amr |
| 原包直接装 S6P = 0% | **维持不变**，阻断在 AArch64 原生库 + DRM/EGL 缺失 + Framelab 自绘管线，与构建链无关 |

### 8.6 可复用产物清单

| 路径 | 用途 |
|---|---|
| `work/penosext-build/ui/package.json` | 已修好的依赖配置（本地 fork + typescript 5.6.3 + overrides） |
| `work/penosext-build/ui/build-inject.js` | Node 24 下绕过 dev-server 的构建入口 |
| `work/penosext-build/ui/verify_amr.py` | .amr 结构 / cert / 字节码 tag 验证 |
| `work/penosext-build/ui/verify_arch.py` | 全包 ELF 扫描（确认 0 个原生二进制） |
| `work/penosext-build/ui/probe_ts.js` | 诊断 typescript 解析版本 |
| `work/penosext-build/ui/8001749644971193.1_2_11.amr` | **Windows 原生构建出的合法 S6P 应用包** |
| `vendor/penosext-aiot-vue-cli/` | 已预置 6 条补丁的打包器 fork |
