# aiot-vue-cli（已入库）

> 来源：<https://github.com/penosext/aiot-vue-cli>
> 上游 commit：`1dee771914ed32cf9e4a522dcb14216444dcaf44`（2025-11-01，subject `uploaded`）
> 位置：`vendor/aiot-vue-cli/`
> 版本：`1.0.32`，license MIT

这是有道词典笔 `.amr` 的**官方打包工具**（`aiot-cli` 命令），
也是上游 `miniapp` 项目 `pnpm -C ui package` 时实际调用的那个包。

---

## 一、为什么入库（而不是像其他 vendor 一样排除）

之前 `vendor/` 下的东西（QuickJS、工具链、设备库）都是「可重新下载」的，所以排除。
这个包不同：

1. **它本身是构建链的核心**，不是外部依赖
2. **上游仓库自带 11 个平台二进制**（`cli-libs/aiot-qjsc-tool/assets/bin/`），
   其中 Windows 用的 3 个（`qjsc20200705.exe` + 2 个 DLL）是能在本机直接跑的关键
3. 我们的 `.gitignore` 有 `*.exe` / `*.dll` 全局规则，会把它们挡掉，
   所以专门加了 `!vendor/aiot-vue-cli/cli-libs/aiot-qjsc-tool/assets/bin/**` 例外

### 入库内容

| 项 | 值 |
|---|---|
| 文件数 | 155 |
| 体积 | 19.0 MB |
| 嵌套 `.git` | 已移除（避免变成 gitlink，上游 commit 记在本文件里） |

---

## 二、目录构成

```
aiot-vue-cli/
├── src/                          CLI 本体（Node）
│   ├── cli.js                    入口（package.json 的 bin 指向这里）
│   ├── index.js
│   ├── cli-actions/              build / create / adb / upload / simulator / web
│   ├── rollup-plugins/           app / asset / falcon-module / falcon-vue / image ...
│   ├── libs/                     rollup.config、parser、appinfo
│   └── check-update/             版本检查
├── cli-libs/                     内置依赖
│   ├── aiot-qjsc-tool/           ★ QuickJS 字节码编译器封装
│   │   ├── index.js
│   │   └── assets/bin/           ★ 11 个平台二进制（见下）
│   ├── vue/                      Vue runtime + vue-template-compiler
│   ├── falcon-jsfm/              falcon 运行时
│   └── falcon-styler/            样式处理
├── web-libs/                     falcon-vue-render / falcon-vue-precompiler
├── web-loaders/                  falcon-vue-loader（Vue 单文件组件加载）
├── assets/
├── package.json
├── push.sh
└── README.md
```

### 平台二进制清单（`cli-libs/aiot-qjsc-tool/assets/bin/`）

| 平台 | 文件 | 大小 |
|---|---|---|
| **win32** | `qjsc20200705.exe` | 3,033,818 B |
| **win32** | `libgcc_s_dw2-1.dll` | 938,157 B |
| **win32** | `pthreadGC-3.dll` | 149,774 B |
| linux | `qjsc20200705` | 3,433,976 B |
| darwin/arm64 | `qjsc20200705` | 1,020,241 B |
| darwin/x64 | `qjsc20200412` / `20200705` / `20200906` | ~1.1–1.2 MB |
| darwin/x64 | `qjscbn20200412/0705/0906` | ~1.3–1.4 MB |

> **`qjsc20200705` 就是 QuickJS 的字节码编译器**。
> `*.js.bin` 文件就是它产出的——这解释了为什么手搓打包脚本一直要处理字节码格式。

### 与 `vendor/aiot-qjsc/` 的关系

`vendor/aiot-qjsc/` 里的 3 个文件与
`cli-libs/aiot-qjsc-tool/assets/bin/win32/` 下的**完全相同**
（MD5 逐一比对：`qjsc20200705.exe C98425788F78`、`libgcc_s_dw2-1.dll 78F52AFC67B9`、
`pthreadGC-3.dll 1EEBAECBB710`）。

即 `aiot-qjsc/` 是这三个文件的**独立提取副本**，已被 `.gitignore` 忽略。
入库后它是冗余的，保留只为不打断现有脚本的路径引用。

---

## 三、怎么用

### 前置：Node

本机 Node 不在 PATH，位于：

```
E:\A DL\lan-share-v1.5.003-windows-portable\node\node.exe
```

使用前把该目录加入 PATH：

```powershell
$env:PATH = "E:\A DL\lan-share-v1.5.003-windows-portable\node;$env:PATH"
node --version
```

### 安装依赖

这个包没有自带 `node_modules`，需要装（依赖多，且含 `webpack@3` 等老版本）：

```powershell
cd vendor\aiot-vue-cli
npm install
```

装完后可全局链接，得到 `aiot-cli` 命令：

```powershell
npm link
aiot-cli --help
```

或直接在项目里按相对路径调用：

```powershell
node vendor\aiot-vue-cli\src\cli.js --help
```

### 关键参数

上游 `miniapp` 的 `package.json` 用的是：

```json
"build":   "aiot-cli -p",           // 只打包
"package": "aiot-cli -c -q -p"      // 压缩 + 量化 + 打包
```

其中 `-q` 就是走 `aiot-qjsc-tool` 把 JS 编译成 `.js.bin` 字节码。

---

## 四、已知问题（上游 miniapp 的 CI 里在打补丁）

`penosext/miniapp` 的 workflow 在 `pnpm install` 之后、`build.sh` 之前执行了 6 条 `sed`，
修改 `node_modules/aiot-vue-cli` 里的文件：

| 文件 | 补丁 |
|---|---|
| `src/libs/rollup.config.js` | 插入 `@rollup/plugin-typescript` |
| `src/libs/rollup.config.js` | `replaceValues` 加 `'defineComponent': ''` |
| `src/libs/parser.js` | `compiler.parseComponent(...)` → `compiler.parse(...).descriptor` |
| `web-loaders/falcon-vue-loader/lib/parser.js` | 同上 |
| `web-loaders/.../template-compiler/index.js` | `compiler.compile` → `compiler.compileTemplate` |
| `cli-libs/index.js` | vue-template-compiler 路径 → `@vue/compiler-sfc` |

**这些补丁只为 Vue 3 服务。** 我们的 `projects/browser-miniapp` 是 Vue 2，
`vue-template-compiler` 原生可用，理论上**不需要打这些补丁**。

这也是当年手搓打包脚本的直接原因之一。

---

## 五、后续可做

- [ ] `npm install` 后跑通 `aiot-cli -p`，用它替换 `projects/browser-miniapp/build_amr_v2.py`
- [ ] 对比 `aiot-cli` 产出的 manifest 与我们手写的差异（尤其 `cert` 与 `quickjs` 字段）
- [ ] 验证 `-q` 产出的 `.js.bin` 与我们现有字节码补丁的兼容性
