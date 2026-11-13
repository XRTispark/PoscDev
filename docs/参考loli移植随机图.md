# 参考 loli 移植随机图：进展与结论

> 时间：2026-11-13 22:22
> 目标：用设备上唯一稳定运行的完整应用 **loli (8001687764241341 v2.1.9)** 作为参照，救活黑屏的随机图

---

## 一、loli 为什么能跑（关键发现）

### loli 自带 bridge 库

```
/userdisk/secondary/miniapp/data/mini_app/pkg/8001687764241341/a/libs/libjsapi_bridge_92276948.so
  10,366,512 B   md5 bc04074d3363b39d8dfd26ac6cd8f503
```

manifest 里明确登记：

```json
"libs/libjsapi_bridge.so": {
  "size": 9477652,
  "md5": "0bc8ebefa1202e48df374217995d1a12"
}
```

> 注意：manifest 记的是 **9,477,652 / 0bc8ebef…**，设备上实际是 **10,366,512 / bc04074d…**
> —— 说明设备上这份是**被改过的**（正是 `输入法修复说明.md` 里 RimeIme→Spell 那套改动的变体）。

### 这个库注册的模块（从字符串提取）

```
[bridge] custom_init_jsapis 注册 bridge 模块加载器
[bridge] module_init 开始，S6 版本
[bridge] Shell   模块注册完成
[bridge] Video   模块注册完成
[bridge] Audio   模块注册完成
[bridge] Files   模块注册完成
[bridge] Fetch   模块注册完成
[bridge] RimeIme 模块注册完成
[bridge] Dbase   模块注册完成
```

**顶层模块名 = `bridge`**（字符串表里 `bridge\0` 紧跟 `[bridge] custom_init_jsapis`）。

### loli 的 JS 怎么用它

```
tools_files.js.bin 的 atom 表：
  0x0c "tools_files.js"    ← 模块自身名
  0x0c "bridge"            ← require 的目标
```

即 `require('bridge')`，然后 `bridge.Files` / `bridge.Shell` / `bridge.Fetch`。

---

## 二、随机图要的东西不一样

### v1.4.4 的 atom 表开头

```
0x04 "fs"    ← 第 0 号原子，模块列表第一个
0x02 "s"  0x02 "n"  0x02 "i" ... （单字符原子，压缩过的标识符）
```

**它 `require('fs')`，不是 `require('bridge')`。**

### 设备上不存在 fs 模块

```
$ find / -name 'fs.js*'          → 空
$ ls /etc/miniapp/resources/framework/js_modules/
   events.js.bin  qjs-dbus.js.bin  util.js.bin     ← 只有这三个
$ find /pkg -name '*fs*.so'      → 空
```

框架用的是 `requireModule` 机制（`js-framework.min.bin` 里有
`[JS Framework] Failed to requireModule("...")`），模块要么来自
`framework/js_modules/`，要么由某个 `.so` 注册。

**`fs` 两边都没有。**

---

## 三、注入实验（已完成）

### 做法

把 loli 的 bridge 库塞进随机图包，更新 manifest：

```bash
python tools/rebuild/inject_bridge.py work/pkg_144_clean \
    releases/cvi/randompic144_withbridge.amr
```

产物：2,810,138 B，4 个条目（manifest + app.js.bin + app_icon.png + libs/libjsapi_bridge.so）

### 踩坑：安装器假成功

第一次 `miniapp_cli install` 返回 `{"ret": 0}`，但 `libs/` 没出现。
原因：**该 app 当时正在运行（`duration=810` 秒）**，安装器拒绝覆盖。

**必须 `uninstall` 再 `install`：**

```bash
miniapp_cli uninstall 8001793430496591
miniapp_cli install /tmp/rp144.amr
```

这次成功，`libs/libjsapi_bridge_1462143121.so`（11,255,376 B）已落盘。

### 启动结果：部分改善，但仍黑屏

**改善的部分：**

```
init->95 local dynamic_load_jsapi .../libs/libjsapi_bridge_1462143121.so   ← .so 加载成功
```

不再有 `ReferenceError: 'bridge' is not defined`。

**仍然失败的部分：**

```
fpath(/etc/miniapp/resources/framework/js_modules/fs.js.bin) stat failed, errno 2
fpath(/etc/miniapp/resources/framework/js_modules/fs.js) stat failed, errno 2
read jsfm file failed: .../js_modules/fs.js
ReferenceError: could not load module filename 'fs'
TypeError: not a function
TypeError: cannot read property 'onShow' of undefined
```

**画面仍是纯黑（1 种颜色）。**

---

## 四、结论：差一层适配

| 环节 | 状态 |
|---|---|
| 原生库加载 | ✅ 成功（注入后） |
| `bridge` 全局对象 | ✅ 存在（loli 库提供） |
| **`require('fs')`** | ❌ **失败 —— 设备没有 fs 模块** |

随机图假设宿主提供 `fs` 模块（Node 风格：`fs.readFile` / `fs.writeFile`）。
loli 的库提供的是 `bridge.Files.*`，**API 形状完全不同**：

| 随机图期望 | loli 实际提供 |
|---|---|
| `require('fs')` → 模块对象 | `require('bridge')` → `.Files` / `.Shell` / `.Fetch` |
| `fs.readFile(path)` | `bridge.Files.readFile(...)`（签名待确认） |
| `fs.writeFile(...)` | `bridge.Files.writeFile(...)` |
| `fs.execShell(cmd)` | `bridge.Shell.execAsync(cmd)` |

> 旁证：同批次日志里另一个应用报
> `[cvi] Shell.execAsync MISSING (bridge=object)`
> —— 说明 `Shell` 的方法名是 `execAsync`，不是 `execShell`。

---

## 五、三条可行路线（按可行性排序）

### 路线 1：给包补一个 `fs.js.bin` 模块（推荐）

在包里增加一个 `fs.js.bin`，内容是一个**把 bridge 适配成 fs 形状的 shim**：

```js
// fs.js —— 适配层
var bridge = require('bridge');
var FS = bridge.Files;
exports.readFile = function(p, cb) { return FS.readFile(p) }
exports.writeFile = function(p, d) { return FS.writeFile(p, d) }
exports.execShell = function(c) { return bridge.Shell.execAsync(c) }
// ... 按随机图实际调用的方法补齐
```

然后把它放进包内，并在 manifest 的 cert 里登记。

**前提**：需要知道框架怎么解析 `require('fs')` 的路径。
从日志看它会找 `framework/js_modules/fs.js` —— 那是**系统只读目录**，
所以可能得靠 `.so` 注册，或者在 `app.js` 最前面直接定义全局 `fs`。

> 更简单的变体：既然 `app.js.bin` 是单文件，可以在**它之前**注入一段
> 定义全局 fs 的 JS。但 `.bin` 是字节码，拼接需要重新编译。

### 路线 2：改字节码（不推荐，风险高）

把 atom 表里的 `fs`（0x04 0x66 0x73）改成 `bridge` 不行（长度不同）。
改成等长名字如 `fs\0\0` 也无济于事 —— 需要的是模块内容，不只是名字。

### 路线 3：拿随机图的 CVI 适配版

两个 appid 商店都返回 `rollingBack: 407`，暗示已回滚下架。
可以试试向原作者（`pixiv.yuki.sh` 这个域名是它的 API）要 CVI 版。

### 路线 4：自己重写（最确定但工作量大）

v1.7.9 已经是重写版（去掉了 shell/curl/ffmpeg，改用 `$falcon.jsapi.http`），
理论上最接近可移植。可以基于它重写一个只依赖
`$falcon.jsapi.http.request` + `$falcon.jsapi.storage` 的版本。

---

## 六、本次产物

| 文件 | 说明 |
|---|---|
| `tools/rebuild/inject_bridge.py` | 通用注入脚本（往 amr 加 so + 重建 manifest） |
| `releases/cvi/randompic144_withbridge.amr` | 注入 loli bridge 的 v1.4.4（已验证 .so 可加载） |
| `work/loli_ref/` | loli 的 app.js.bin / bridge 库 / manifest 参照 |
| `work/pkg_144_clean/` | 纯净源目录（3 个原始文件） |

### 可复用的两条经验

1. **`miniapp_cli` 安装正在运行的 app 会静默失败**（返回 ret:0 但不写入）
   → 必须 `uninstall` 再 `install`
2. **安装器会把 `.so` 重命名**为 `libjsapi_bridge_<随机数>.so`
   → 判断是否装上要看目录，不能只看文件名
