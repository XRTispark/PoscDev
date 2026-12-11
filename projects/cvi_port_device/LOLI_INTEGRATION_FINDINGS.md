# 结论：集成进 loliapp 的可行性验证

> 时间：2026-11-13　设备 S6P　全部真机实测

## 你提出的思路

> 把这个功能集成至 loliapp 中，或直接调用 loliapp 的 shell

## 验证结果（三条，按重要性排序）

### ① 包级权限不成立 —— 换包也没用 ❌

**实验**：把探针模块装进**真正的 loli 包**（appid 8001687764241341，替换 `apps_assis.js.bin`），
用 `miniapp_cli start 8001687764241341 apps_assis` 加载该页。

**结果**：
```
[LOLI-PROBE] typeof require = undefined
[LOLI-PROBE] require(bridge) THREW: ReferenceError: 'require' is not defined
[LOLI-PROBE] NO BRIDGE
```

即：**即使是 loli 自己的包、自己的页面槽位，我的代码仍然拿不到 `require`。**

### ② loli 原始页面却完全正常 ✅

同一包、同一时刻加载 loli 自己的 `tools_files` 页面：

- 零错误
- 界面正常渲染出真实文件列表（`/userdisk/loli/`、`al_assis_history.db` 等）
- 说明它确实拿到了 `bridge.Files`

**所以权限不是按包授予的，而是按模块授予的。**

### ③ 决定性的机制 —— 差异只在 import 语句

对比四个模块的字节码原子表 `[01]` 位置：

| 模块 | atoms[01] | 含义 |
|---|---|---|
| loli `tools_files` | **`'bridge'`** | 源码首行 `import bridge from 'bridge'` |
| loli `index` | **`'bridge'`** | 同上 |
| loli `apps_assis`（原始 955B，不调原生） | `'e'` | 变量名 |
| 我方探针 | `'e'` | 变量名 |

**规律**：凡是需要原生能力的 loli 模块，`[01]` 都是 `'bridge'` —— 即模块的
**external 依赖声明**。写了这个声明，框架加载时才会把 `bridge` 注入模块作用域。

我方探针没有这个声明（我用的 `require('bridge')` 编译后虽然也有 `'bridge'` 原子，
但位置和语义不同，未能触发注入）。

## 为什么 `import bridge from 'bridge'` 编译不过

实测三种写法：

| 写法 | 编译结果 |
|---|---|
| `import b from 'bridge'` | ❌ `cannot open /tmp/bridge` |
| `import b from './bridge'` | ❌ 同上 |
| `import b from './bridge.js'` | ✅ 通过（但变成普通相对模块，不触发注入） |

**裸模块名 `'bridge'` 必须由打包器的 external 配置处理**，`qjsc_mod` 会当文件路径去找。

loli 之所以能编出 `'bridge'` 依赖，是因为官方 `aiot-cli` / rollup 把它标为 external，
产出的字节码依赖表直接写了 `bridge`，没有对应文件。

## 完整结论

| 方案 | 可行性 |
|---|---|
| 把功能集成进 loliapp 包 | ❌ 不行。包级无特权的，模块级才有 |
| 替换/调用 loliapp 的 shell | ❌ 不行。`bridge` 只注入到带 external 声明的模块 |
| 修改 loli 某个已有 bridge 声明的模块，让它转调我的功能 | ⚠️ **理论可行，但需手改字节码** |
| 用官方 aiot-cli 构建自己的包 | ✅ 确定可行（会产出正确 external 声明） |

## 唯一剩下的技术路线（手工注入依赖声明）

**思路**：loli 的 `tools_files.js.bin` 已经带 `bridge` 声明且能工作。
若把它的**业务代码**替换成我的移植逻辑、保留其**模块头部（依赖表）**，
框架就会照常注入 `bridge`。

**难点**：
1. 模块头部不只是原子表，还含函数体字节码、常量池、行号表，
   直接拼接需要精确重算所有偏移与索引
2. 更现实的做法是：改 loli 某模块内部的**函数体**，让它去调用我注入的全局函数

**成本估计**：需要写一个 QuickJS 字节码编辑器（解析/序列化 + 索引修正），
工作量约 2-3 天，且不确定性较高。

## 附带确认的设备事实（有复用价值）

1. **页面启动参数格式**：`miniapp_cli start <appid> <模块名>`（**不带 `--`**）
   框架按 `<包目录>/<参数>.js.bin` 加载，找不到再查 `/etc/miniapp/resources/framework/js_modules/`
2. **loli 的 so 与 cert 不一致**：设备上实际是 `libjsapi_bridge_92276948.so`（10366512 B, md5 `bc04074d...`），
   而 cert 写的是 `libs/libjsapi_bridge.so`（9477652 B, md5 `0bc8ebef...`）。
   重打包时必须用真实 so + 修正 cert，否则 `install failed: 2`。
3. **重打包 loli 包可以安装成功**（已实测 `ret: 0`），只要 cert 与内容一致。
4. loli 备份在 `/userdisk/cvi_port/loli_backup/`（14.3MB，50 项），本地备份在 `%TEMP%\loli_pkg`。
