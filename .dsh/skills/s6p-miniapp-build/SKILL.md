---
name: s6p-miniapp-build
description: 从源码构建 S6P/CVI 词典笔 miniapp 的 .amr 包（qjsc 编译、manifest 与 cert 生成、ZIP 打包）并对构建产物做结构验收。
---

# S6P / CVI miniapp 构建

把 JS/TS 源码打成 S6P（CVI, ARM32）可安装的 `.amr`。三条路线：

| 路线 | 适用 | 入口 |
|---|---|---|
| 手写包（qjsc + 自写打包） | 纯 JS 小应用 | `projects/miniapp-template/build.py`、`projects/randompic/build.py` |
| aiot-vue-cli 工程（Vue 3 SFC） | Loli3 等大工程 | `work/loli3-rewrite/ui` + `build-inject.js` |
| 纯 JS 包 | 不想走 qjsc | 直接放文本 `app.js`（见第 7 节） |

---

## 1. 工具链与前置

| 工具 | 位置 |
|---|---|
| 官方 qjsc | `vendor/aiot-qjsc/qjsc20200705.exe`（3,033,818 B）；同级 `libgcc_s_dw2-1.dll`、`pthreadGC-3.dll` 必须同在，否则 `0xc0000135`。`vendor/aiot-vue-cli/cli-libs/aiot-qjsc-tool/assets/bin/win32/` 有 MD5 相同的副本；`projects/randompic/`、`projects/miniapp-template/` 各带一套 |
| 取字节数组 | `tools/analyze/extract_qjsc_array.py <in.c> <out.js.bin>` |
| 包体检 | `python tools/rebuild/amr_lint.py <x.amr>` |
| Python | `py -3`（`python` 可能是失效的商店别名） |
| 7-Zip | `C:\Program Files\7-Zip\7z.exe` |
| Node | `C:\Users\34784\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin`（不在 PATH，必须自己加） |
| pnpm | 必须 `...\dependencies\pnpm\dist\pnpm.mjs`；`bin\pnpm.cjs` 会 `ERR_MEMORY_ALLOCATION_FAILED` |

> `vendor/quickjs-win64` 的 qjsc **不可用**：它产出字节码版本 2（首字节 `0x02`），设备报 `invalid version (2 expected=1)`。设备要求 `BC_VERSION = 1`。必须用 `qjsc20200705.exe`（首字节 `0x01`）。

---

## 2. qjsc 编译：参数逐项含义

```powershell
cd <js 文件所在目录>
..\..\vendor\aiot-qjsc\qjsc20200705.exe -m -M bridge -N qjsc_app_js -o app.js.c -c app.js
```

| 参数 | 含义 / 约束 |
|---|---|
| `-c <name>` | 只输出 C 字节数组；输入必须是**当前目录下的文件名**（basename），不能是绝对路径 |
| `-m` | 以 ES module 编译。**必须带**，否则 atom 表里没有 `"app.js"` 模块名 |
| `-M bridge` | 把 `bridge` 声明为 external 模块，运行期由框架注入。**每个模块都要带**：凡源码里 `import ... from 'bridge'`，以及被 import 链递归解析到的模块，整条链上每个模块都要 `-M bridge`；缺了报 `could not load module filename 'bridge'`。`-M` 可重复、不能逗号分隔。不用 bridge 的模板（`miniapp-template`）不带此参数 |
| `-N <cname>` | 生成的 C 变量名（`const uint8_t qjsc_app_js[...]`）；用于从 .c 精确定位数组 |
| `-o <cfile>` | 输出 .c 路径，通常 `app.js.c` |
| `-c app.js` | 输入文件名（相对 cwd） |

**关键**：`-m` 下传绝对路径会让 atom 表变成 `C:\...\app.js`，设备加载不到模块。所以 `subprocess` 要把 `cwd` 设为文件所在目录，参数只给 basename。多模块（`pages/index/`、`libs/`、`src/utils/`）各自执行，`cwd` 跟着换。

其它可选参数：`-p` 前缀、`-S` 栈大小、`-fno-*` 裁剪语言特性（`-x` 不要加）。

---

## 3. 从 .c 提取 .js.bin

`.c` 里是 `const uint8_t NAME[N] = { 0x01, 0x18, ... };`，按十六进制还原即可：

```python
import re
txt = open('app.js.c', encoding='utf-8', errors='replace').read()
m = re.search(r'const uint8_t\s+\w+\[\d+\]\s*=\s*\{(.*?)\};', txt, re.S)
data = bytes(int(x, 16) for x in re.findall(r'0x([0-9a-fA-F]{2})', m.group(1)))
open('app.js.bin', 'wb').write(data)
assert data[0] == 0x01
```

现成脚本：`python tools/analyze/extract_qjsc_array.py app.js.c app.js.bin`。
坑：`-c` 会顺带写出调试映射文件（实测 `<out_bin>.json` / `<name>.bin.json` / `<cfile>.json` 之一），**必须删除**，否则会被打进包。`randompic/build.py` 的 `compile_module()` 已处理并顺手 `os.remove(cfile)`。

---

## 4. manifest.json 与 cert

`.amr` 就是标准 ZIP（deflate，路径分隔符 `/`，`manifest.json` 放第一个条目）。manifest 必填四项来自 99 个官方包实测：

```jsonc
{
  "appName": "randompic",          // 必填
  "version": "1.0.0",              // 必填
  "appid": "8001793430497120",     // 必填，16 位数字（8/9 开头）
  "icon": "app_icon.png",          // 可选；空串会桌面显示异常，建议指向真实文件
  "quickjs": { "version": "20200705", "bigNum": false },  // 可选
  "props": { ... },                // 桌面启动必需，见下
  "single-js-bundle": false,       // 仅单文件纯 JS 用，99 个里只有 1 个
  "cert": {                        // 必填
    "app.js.bin": { "size": 2328, "md5": "..." }
  }
}
```

**cert 规则**：

- `cert` 覆盖包内**除 `manifest.json` 与 `app_icon.png` 之外**的全部文件（`app_icon.png` 不计入是工具链行为；其余文件如 `.so`、图片、`libs/` 都要登记）。
- 每项严格是 `{"size": 字节数, "md5": 32 位小写 hex}`，键是包内**相对路径**（用 `/`）。
- 改了任何文件（重编译 js、换 `.so`、改图片、改 manifest 以外的一切）**必须重算 size+md5**，否则设备 `install failed: 2`。`tools/rebuild/rebuild_*.py` 就是干这个的。
- 打包脚本示例（与 `randompic/build.py` 同型）：

```python
files = {}                       # 包内相对路径 -> bytes
files['app.js.bin'] = compile_module(...)
files['libs/libjsapi_bridge.so'] = open(so, 'rb').read()
cert = {k: {'size': len(v), 'md5': hashlib.md5(v).hexdigest()} for k, v in files.items()}
manifest = {'appName': ..., 'version': ..., 'appid': ..., 'icon': '',
            'quickjs': {'version': '20200705', 'bigNum': False}, 'props': PROPS, 'cert': cert}
with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
    z.writestr('manifest.json', json.dumps(manifest, indent=2, ensure_ascii=False))
    for k, v in files.items(): z.writestr(k, v)
```

---

## 5. props：桌面点击黑屏的根因

manifest 顶层**缺 `props`** 时：`miniapp_cli start` 能跑，但从桌面点图标进入就**黑屏**（设备 `packages.json` 里登记成 `props = null`，桌面依赖 `props.addDesktop[当前平台]`）。两种补法：

```python
# 补法 A：空对象即可（Loli3、browser-miniapp 的做法）
'props': {}
# 补法 B：32 个平台键全 true（randompic / miniapp-template 的做法）
'props': {'addDesktop': {'almond_platform': True, 'apollo_platform': True, ... 'y24_platform': True}}
```

`props` 允许键：`supportUnInstall addDesktop Preload Bootup desc supportCleanUp cleanUpThreshold hidden showInList`；`addDesktop` 是 32 键对象；`Bootup: ["index"]` 为开机自启页；`Preload` 实测全 false。

装完包后 `packages.json` 可能还是旧的：`adb shell "killall miniapp"`（守护进程自动拉起会重新登记）。验收时**桌面点击 + `miniapp_cli start` 两条路都要走**。

---

## 6. 构建后验收（看结构，不看 md5）

同一份源码两次构建，**MD5 不可复现**：ZIP 条目时间戳不同、`manifest.json` 里 `cert` 键序不同（`manifest.json` 不计入 cert，语义等价）。任何「md5 应等于 xxx」的验收标准都是错的。改看结构性指标：

| 指标 | Loli3 当前基线 |
|---|---|
| 条目数 | 34 |
| cert 全过 | 32 OK / 0 BAD |
| 全部 `.js.bin` 首字节 | `0x01`（18 个） |
| `manifest.appName` | `Loli3` |
| manifest 含 `props` | 是 |

校验脚本：`python work\loli3-rewrite\ui\verify_amr.py`（ZIP/manifest/cert/tag）、`verify_arch.py`（ELF 扫描，纯 JS 包应 0 个）、`verify_atoms.py`（atom 表 + 文案）；通用 `python tools/rebuild/amr_lint.py <x.amr>`（会查 zip CRC、manifest、必填字段、cert size+md5、未受签文件、icon、`.js.bin` 首字节、路径反斜杠）。

最小自检片段：

```python
z = zipfile.ZipFile(amr); mf = json.loads(z.read('manifest.json'))
assert all(len(d := z.read(rel)) == i['size'] and hashlib.md5(d).hexdigest() == i['md5']
           for rel, i in mf['cert'].items())
assert all(z.read(n)[0] == 0x01 for n in z.namelist() if n.endswith('.js.bin'))
```

---

## 7. 纯 JS 包：绕过字节码

99 个官方包里有 27 个**直接放纯文本 `app.js`**，没有 `.js.bin`；运行时两种都认。好处是源码可读、可改、省掉 qjsc。

- 入口约定：`class App extends $falcon.App`，`$falcon.__AppClazz = App`，`$falcon.__loadModuleDefault = async function(fileName){...}`（页面用 `import('./pages/xxx.js')` 动态加载），`App.meta = { pages: {...}, options: {...} }`。
- 不走字节码时，`cert` 一样要登记 `app.js`（它的 md5 照算），首字节检查只对 `.js.bin` 做。
- `single-js-bundle: true` 是最后手段（官方只有恐龙跳跃 1 个），它让 `__loadModuleDefault` 走另一条加载路径。

---

## 8. 路线 A：手写包脚本（randompic / miniapp-template）

模板：`projects/miniapp-template/`（`app.js`、`pages/index/index.js`、`build.py`、`app.js.bin`、`index.js.bin`、`qjsc20200705.exe` + 2 DLL、`myapp.1.0.0.amr`）。复制一份改 `APPID`/`APPNAME`/`VERSION`/`MODULES` 即可起新工程。
构建 randompic（工程自带 qjsc，不依赖 vendor）：

```powershell
cd E:\A CODING\LoliCVi
py -3 projects\randompic\build.py            # 编译 + 打包
py -3 projects\randompic\build.py --install  # 再 adb push/install/start
```

- `MODULES` 决定「包内文件名 → 源文件」，当前是 `app.js.bin` ← `app.js`、`index.js.bin` ← `pages/index/index.js`。
- `randompic/build.py` 的 qjsc 带 `-M bridge`（工程 import bridge），且附 `libs/libjsapi_bridge.so`（源 `work/loli_ref/libjsapi_bridge.so`）。`miniapp-template/build.py` 不带 `-M`。
- adb 路径硬编码 `E:\A DL\adb.exe`；安装命令必须带 `LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs`：

```bash
adb push x.amr /tmp/
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/x.amr"
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli start <appid> <page>"
```

调试铁律：`console.log` 不进日志，只用 `console.warn`/`console.error`；应用已运行时 `start` 不会重载，必须 uninstall→install。

---

## 9. 路线 B：Loli3（aiot-vue-cli 工程）

```powershell
$env:PATH = "C:\Users\34784\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\node\bin;$env:PATH"
cd E:\A CODING\LoliCVi\work\loli3-rewrite\ui
# 首次：pnpm install（必须用 dist/pnpm.mjs，不是 bin/pnpm.cjs）
node "C:\Users\34784\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\pnpm\dist\pnpm.mjs" install
node build-inject.js
```

- **必须在 `ui/` 目录下执行**：图片产物文件名是 `md5(path.relative(appRoot, 原始id))`，原始 id 是字面量 `./images/x.png`，cwd 不对会算错 hash → 图片缺失。不要从仓库根跑 `node work/loli3-rewrite/ui/build-inject.js`。
- 不要用 `aiot-cli` 原命令：`cli.js` 顶层 require 的 `webpack-dev-server 2.x → spdy` 用了 Node 24 已删除的 `process.binding('http_parser')`。`build-inject.js` 绕过 cli.js，直接 `AppInfo.init(cwd)` + `deviceBuild({compress:true, qjsc:true, pack:true, mock:false})`。
- `typescript` 必须钉 **5.6.3**（写在 `devDependencies`；pnpm 10 忽略 `pnpm.overrides`）。装到 7.x 会让 `@rollup/plugin-typescript` 报 `Cannot read properties of undefined (reading 'ES2015')`。
- 产物：`ui/8001687764241399.3_0_0.amr`（约 147,824 B，结构见第 6 节）。成功日志含 `应用构建成功` / `打包成功` / `deviceBuild return: 0`，耗时约 5–9 秒。
- **构建失败可能先把 `ui/*.amr` 删掉再报错**（实测 3 次里 2 次）。每次跑之前先备份：

```powershell
Copy-Item ui\*.amr artifacts\pre_build_$(Get-Date -Format 'HHmmss').amr
```

- **产物落盘比进程退出晚 1–3 秒**：脚本里紧跟构建就校验要 `Start-Sleep -Seconds 2` 或轮询，否则误判「构建失败」。
- `src/app.json` 的 `pages` 每个键都要有真实 `.vue`（缺则 rollup 报 `Entry module cannot be external (src/pages/*.vue)`，报错页名随调度变化，看 `Promise.all (index N)`）。顶层补 `props: {}` 才能从桌面启动；改完重跑 `node build-inject.js`，manifest 的 `props` 与 cert 会一起重算。

---

## 10. 截断 ZIP 包的处理

有些官方包是**截断 ZIP**：无 EOCD，`zipfile` 报 `BadZipFile: File is not a zip file`，但头部 `50 4B 03 04` 正常。这类包不能直接当移植输入或构建模板，先用 7-Zip 修复/提取再重打：

```powershell
& "C:\Program Files\7-Zip\7z.exe" x x.amr -o解压目录 -y   # 提取（脚本里即 tools/rebuild/rebuild_1143_trunc.py 的用法）
# 提取后，用 build.py 的打包逻辑重建 manifest + cert
```

重打时注意 cert 必须按新内容全量重算。

---

## 11. 坑表（都是实测踩过）

| # | 现象 | 原因 / 解法 |
|---|---|---|
| 1 | `invalid version (2 expected=1)` | 用了 `vendor/quickjs-win64` 的 qjsc（产 `0x02`）。换 `qjsc20200705.exe` |
| 2 | 手动把 `0x02` 改 `0x01` 仍 `invalid atom index` | 必须真编译，不能改字节 |
| 3 | 明文 JS 塞进 `.js.bin` 报 `invalid version (47 expected=1)` | 要么真编译，要么整条走纯 JS 包 |
| 4 | qjsc 退出码 `0xc0000135` | 缺 `libgcc_s_dw2-1.dll` / `pthreadGC-3.dll`，与 exe 放同目录 |
| 5 | atom 表里模块名是绝对路径，加载失败 | `-m` 时传了绝对路径；cwd 切到文件目录，只传 basename |
| 6 | atom 表没有 `"app.js"` 模块名 | 漏了 `-m` |
| 7 | `could not load module filename 'bridge'` | 漏 `-M bridge`；import 链上**每个**模块都要带，且 `-M` 只能重复不能逗号分隔 |
| 8 | 包内多出 `app.js.bin.json` 之类文件 | qjsc `-c` 的调试映射没删；删掉 `<out>.json` / `<name>.bin.json` / `<c>.json` |
| 9 | 设备 `install failed: 2` | 改过包内文件却没重算 `cert` 的 size+md5 |
| 10 | 桌面点击黑屏，`miniapp_cli start` 正常 | manifest 缺 `props`（`packages.json` 记 `props=null`）。补 `props: {}` 或 `props.addDesktop` 32 键；装完 `killall miniapp` 刷新登记 |
| 11 | 图标显示异常 / 桌面不出现 | `icon` 指向不存在的文件或空串；放真实 `app_icon.png`（它不计入 cert） |
| 12 | ZIP 打不开 / `BadZipFile` | 截断包，用 7z 修复或提取重建，别直接二次打包 |
| 13 | 构建 `exit=1` 且 `ui/*.amr` 没了 | 构建失败会先删旧产物；每次先备份 `ui/*.amr` |
| 14 | 构建刚返回 `Get-ChildItem` 找不到 amr | 落盘延迟 1–3 秒，等 2 秒再读 |
| 15 | `node build-inject.js` 报 `No such module: http_parser` | 用了 `aiot-cli` 原命令；改 `build-inject.js` |
| 16 | `@rollup/plugin-typescript` 报 `reading 'ES2015'` | typescript 装成 7.x；钉 `5.6.3` 重装并保留 `pnpm-lock.yaml` |
| 17 | `pnpm.cjs` 报 `ERR_MEMORY_ALLOCATION_FAILED` | 用 `pnpm/dist/pnpm.mjs`；且 Node 要先加 PATH |
| 18 | 页面图片全 404 | 没在 `ui/` 下构建（cwd 决定了图片 hash） |
| 19 | `Entry module cannot be external (src/pages/*.vue)` | `src/app.json` 里声明的页面缺 `.vue`；报错页名随调度变化，查全部页 |
| 20 | 构建能过但运行时 `not a function` / `onShow of undefined` | 源码没设 `$falcon.__AppClazz` / `__pages` / `__loadModuleDefault` 三个全局 |
| 21 | 验收 md5 对不上就判失败 | md5 不可复现（ZIP 时间戳 + cert 键序）；改看条目数 / cert / tag / appName |
| 22 | `python` 命令报错或弹商店 | PATH 上的 `python` 是失效别名，用 `py -3` |

---

## 12. 一次完整构建的自检清单

- [ ] qjsc 是 `qjsc20200705.exe` 且 2 个 DLL 在同目录
- [ ] 每个模块都在自身目录、basename 编译，带 `-m`；需要 bridge 的链上全部带 `-M bridge`
- [ ] 每个 `.js.bin` 首字节 `0x01`，提取用的 `-N` 变量名对得上
- [ ] 清理了 `.c` 与 `*.json` 调试映射
- [ ] 所有包内文件都进了 `cert`（`manifest.json`、`app_icon.png` 除外）
- [ ] manifest 有 `props`，`icon` 指向真实图片
- [ ] ZIP 条目以 `manifest.json` 开头，路径全用 `/`
- [ ] `amr_lint.py <amr>` 0 error；`verify_amr.py` 结构指标达标
- [ ] 桌面点击 + `miniapp_cli start` 两条路径都验证（`props` 问题只有桌面才会暴露）
