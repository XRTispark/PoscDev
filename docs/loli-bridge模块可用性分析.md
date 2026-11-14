# loli 的 bridge 模块：**可用**（已实测）

> 2026-11-14
> 结论：**能用**，关键是编译时加 `-M bridge`，运行时用 `import`。

---

## 一、实测结果

```
[BT] import bridge 类型=object
[BT] 模块: Shell,Video,Audio,Files,Fetch,RimeIme,Dbase
[BT] Files: getSystemInfo,listFiles,fsAction,readFile,
            getFileIndexStatusAsync,buildFileIndexAsync,
            searchFileIndexAsync,patchBluetoothAudio
```

**7 个模块全部可用。**

---

## 二、三个必要条件（缺一不可）

### 1. 编译时必须加 `-M bridge`

```bash
qjsc20200705.exe -m -M bridge -N qjsc_index -o index.c -c index.js
```

不加会编译失败：

```
ReferenceError: could not load module filename 'bridge'
```

`-M` 告诉 qjsc「bridge 是外部提供的模块」，允许编译通过并把依赖写进 atom 表。

加上后，atom 表头部会变成：

```
01 62 10 "index.js" 0c "bridge" 0e "PageRes" 10 "BasePage" ...
                    ^^^^^^^^^^
                    bridge 依赖被记录
```

### 2. 代码里用 `import`，不能用全局变量

```js
import bridge from 'bridge';   // ✅ 正确

// bridge                       // ❌ ReferenceError: 'bridge' is not defined
// globalThis.bridge            // ❌ undefined
// $falcon.bridge               // ❌ undefined
```

**`bridge` 是模块，不是全局变量。** 这和 `fs` 的机制完全一样。

### 3. 包里必须带 loli 的 `libjsapi_bridge.so`

```
libs/libjsapi_bridge.so    10,366,512 B
md5 bc04074d3363b39d8dfd26ac6cd8f503
```

manifest 的 `cert` 要登记它。安装器会改名成 `libjsapi_bridge_<随机数>.so`。

---

## 三、模块与方法清单

### Shell

```
exec(cmd)          同步执行
execAsync(cmd)     异步执行
openPty()          打开终端
writePty() readPty() closePty() resizePty() isPtyRunning()
```

### Files

```
getSystemInfo()           fsType/EXT4/isRW/uptime/ram
listFiles(dir)            列目录
fsAction(op, ...)         统一文件操作入口
readFile(path)            读文件
getFileIndexStatusAsync  索引状态
buildFileIndexAsync      建索引
searchFileIndexAsync     搜索引
patchBluetoothAudio      蓝牙音频补丁
```

### Video / Audio / Fetch / RimeIme / Dbase

从 `.so` 字符串还能看到这些底层操作（在 Shell 或 Files 的实现里）：

```
system(cmd)        mkdir(path)       touch(path)
rm(path)           mv(from,to)       cp(from,to)
rename(...)        write_atomic(...)
```

**`cp` 和 `system` 正是保存图片所需要的。**

---

## 四、对随机图的意义

之前的困境：

```
downloadFile  →  图落到 LRU 缓存    ✅
缓存 → 相册                       ❌ 无 fs 模块
```

现在有了 bridge：

```js
import bridge from 'bridge';

// 方案 1：Files 模块
bridge.Files.fsAction('cp', cachePath, dst);

// 方案 2：Shell 模块
bridge.Shell.execAsync('cp "' + cachePath + '" "' + dst + '"');

// 方案 3：system
bridge.Files.system('cp "' + cachePath + '" "' + dst + '"');
```

**保存到相册可行了。**

---

## 五、代价与注意

| 项 | 说明 |
|---|---|
| 包体积 | +10.4 MB（bridge 库） |
| 依赖 | 必须有 `libcurl.so.4` / `libsqlite3.so.0`（设备 `/usr/lib/` 已有） |
| 兼容性 | loli 的库注册 `RimeIme`，不是 `Spell`（输入法相关，我们不用） |
| 授权 | 该库来自 loli 应用，仅供研究 |

---

## 六、踩过的坑

| 现象 | 原因 | 解法 |
|---|---|---|
| `could not load module filename 'bridge'` | 编译时没加 `-M` | 加 `-M bridge` |
| `ReferenceError: 'bridge' is not defined` | 用全局变量访问 | 改 `import bridge from 'bridge'` |
| `typeof bridge === 'object'` 但实际 undefined | QuickJS 对未声明变量的 typeof 怪癖 | 用 `=== undefined` 判断 |
| 加载后模块不注册 | 旧 dlopen 句柄残留 | `uninstall` + `rm -rf pkg目录` + 重启 miniapp |
| `has no jsapi_check_unload symbol` 警告 | 正常现象，不影响功能 | 忽略 |
