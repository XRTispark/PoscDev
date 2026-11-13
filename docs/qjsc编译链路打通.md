# qjsc 编译链路打通 —— 重大突破

> 2026-11-13 23:20
> **框架能跑我编译的字节码了**，这是本轮最重要的成果。

---

## 一、突破点

从 `penosext/miniapp-template` 仓库拿到官方 aiot 工具链用的 qjsc：

```
vendor/aiot-qjsc/
  qjsc20200705.exe    3,033,818 B   ← 官方 aiot-vue-cli 用的那一个
  libgcc_s_dw2-1.dll    938,157 B
  pthreadGC-3.dll       149,774 B
```

来源：
`https://api.github.com/repos/penosext/miniapp-template/contents/aiot-vue-cli/cli-libs/aiot-qjsc-tool/assets/bin/win32/qjsc20200705.exe`

**这个 exe 产出的字节码首字节就是 `0x01`**，与设备完全匹配。
此前一直用的 `vendor/quickjs-win64` 产出的是 `0x02`，所以全部失败。

---

## 二、实测验证链条

### 第 1 步：产出格式匹配

```bash
qjsc20200705.exe -m -N qjsc_v1 -o app.c -c app.js
```

产物头部：

```
01 18 0c "app.js" 06 "App" 08 "Page" 0e "__pages" 14 "__AppClazz" ...
```

对比设备上能跑的 minesweeper：

```
01 ae 03 0c "app.js" 02 "t" 02 "e" 02 "o" ...
```

**结构一致**（`0x01` + count + `"app.js"` + atom 序列）。

### 第 2 步：设备成功执行我的代码

第一次测试（`appid 8001793430497100`）就打印出：

```
[T] script loaded, falcon=object
```

**JS 代码在设备上跑起来了。**

### 第 3 步：App/Page 类定义成功

```js
class App extends $falcon.App { onLaunch(o){ super.onLaunch(o); console.warn('[T] launch'); } }
class IndexPage extends $falcon.Page { ... }
```

日志：

```
[T] classes defined, App=App Page=IndexPage
[T] registered __AppClazz=function
```

**ES6 class 语法在设备 QuickJS 上正常工作。**

### 第 4 步：完整导出后零错误

关键是把导出挂到 `globalThis`：

```js
globalThis.__AppClazz = App;
globalThis.__pages = { index: IndexPage };
globalThis.__loadModuleDefault = function (m) { return m && m.default ? m.default : m; };
```

日志（`appid 8001793430497104`）：

```
[T] exported __AppClazz=function __pages=object
home-index===topAppId===from 8001793430497103 change to 8001793430497104=isTopChange=true
[APP_UPD] appid 8001793430497104 no updates
```

**没有任何 TypeError，没有 `onShow of undefined`，没有 `$currentPageId` 错误。应用正常启动。**

对比此前所有失败尝试都刷屏：

```
TypeError: not a function
TypeError: cannot read property 'onShow' of undefined
TypeError: cannot set property '$currentPageId' of undefined
```

---

## 三、踩过的坑（全部实测）

| 坑 | 现象 | 解法 |
|---|---|---|
| 用 `vendor/quickjs-win64` 的 qjsc | 字节码 `0x02`，设备读不了 | 换 aiot 官方 qjsc20200705 |
| 缺 DLL | 退出码 `0xc0000135` | 一并下载 `libgcc_s_dw2-1.dll`、`pthreadGC-3.dll` |
| 用 `class App { $falcon.App.call(this) }` | `class constructors must be invoked with 'new'` | 用 `class App extends $falcon.App` |
| 不用 `-m` | atom 表里没有 `"app.js"` 模块名 | 加 `-m`（module 模式） |
| `-m` + 绝对路径 | atom 变成 `C:\Users\...\app.js` | **cwd 切到文件目录，用相对路径 `app.js`** |
| 只设 `__AppClazz` | 仍报 `not a function` | 三个都要设：`__AppClazz` / `__pages` / `__loadModuleDefault` |

---

## 四、还差什么：页面渲染

当前状态：**应用能启动、代码能执行、类能定义、零错误，但画面是黑的。**

原因：框架没有自动实例化 `index` 页面并挂载渲染树。

参考能跑的 minesweeper，它的 atom 表里有：
`render` / `staticRenderFns` / `_compiled` / `_scopeId` / `data-v-xxx`

说明它用的是 **Vue 2 编译产物格式**（`_c` / `_v` / `_s` 那套 render 函数），
而我的 `render(h)` 用的是 Vue 3 的 h 函数风格。

下一步要用 Vue 2 的渲染函数签名：

```js
render: function () {
  var _c = this._c;   // 框架注入
  return _c('div', { staticClass: 'root', style: {...} }, [
    _c('text', { staticClass: 't' }, [_v(_s(this.msg))])
  ]);
}
```

---

## 五、这条路的完整工具链（已验证可用）

```
1. 写 app.js（ES6 class + Vue2 render）
2. 切到 app.js 所在目录
   qjsc20200705.exe -m -N <cname> -o app.c -c app.js
3. 从 app.c 提取字节数组 -> app.js.bin
   python tools/analyze/extract_qjsc_array.py app.c app.js.bin
4. 打包 amr（manifest + app.js.bin [+ libs/]）
5. adb push → miniapp_cli uninstall → install → start
```

**不需要 node、不需要 pnpm、不需要 aiot-cli、不需要 Linux。**

---

## 六、产物

| 文件 | 说明 |
|---|---|
| `vendor/aiot-qjsc/` | 官方 qjsc + 两个 DLL（可用） |
| `tools/analyze/extract_qjsc_array.py` | 从 .c 提取字节码 |
| `tools/analyze/qjs_atoms_v1.py` | atom 表解析（格式已破解） |
| `work/qjsc_success.png` | 零错误的启动截图 |
| 设备上 `8001793430497104` | 零错误运行的样例包 |
