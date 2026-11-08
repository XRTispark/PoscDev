# A2 执行结果：换库后仍拿不到 Video —— A 方案终止

> 时间：2026-11-08　appid `8002026091900005`　包 `PenBili-a2.4.0.3.amr`

## 一、A2 做了什么

```
libs/libjsapi_httpjson.so        PenBili（网络）      ✔ 保留
libs/libjsapi_bridge.so          loli（10.3MB）       ✔ 新增
libs/libjsapi_player.so          PenBili播放器        ✘ 移除
player-13790b74.js.bin           适配层（编译产出）    ✔ 替换
```

包 2.72 MB，11 条目，安装成功 `ret: 0`。

## 二、loli 库确实被加载了

日志确认：

```
init->95 local dynamic_load_jsapi .../b/libs/libjsapi_bridge_1121946519.so
```

**loli 的 10.3MB bridge 在 PenBili 的 appid 下加载成功**（设备自动加了 `_1121946519` 哈希后缀）。

## 三、但模块拿不到：全量探测结果

在 player 模块作用域内逐一探测：

| 探测对象 | 结果 |
|---|---|
| `typeof bridge` | `undefined` |
| `globalThis.bridge` | `undefined` |
| `typeof require` | `undefined` |
| `$falcon` | object，**29 键** |
| `$falcon.__JSAPI` | object，**16 键**，只有 `http.*` / `storage.*` |
| `$falcon.__JSAPI.Video` | **undefined** |
| `$falcon.__JSAPI.bridge` | **undefined** |
| `$falcon.__JSAPI.player` | **undefined** |
| `$falcon._modules` | object，**0 键** |
| `$falcon._serviceMap` | object，**0 键** |
| `$falcon.$app` | object，6 键（eventMap/_uniqueId/$falcon/$meta/launchOptions/viewPort） |

`$falcon` 完整 29 键：

```
eventMap, _uniqueId, util, _pageMap, _modules, _serviceMap, App, Page,
__NAVIGATOR, __JSAPI, jsapi, env, navTo, closeApp, closePageByName,
closePageById, $workspace, $dataDir, $appid, $getTopApp,
__AppClazz, __loadModuleDefault, broadcast, startService, startProvider,
stopService, stopProvider, $app, theme
```

**没有 `bridge`，没有 `Video`。**

## 四、根因（本次最重要的发现）

loli 库里的日志串揭示了它的模块注册方式：

```
[bridge] custom_init_jsapis ...
bridge
[bridge] Shell ...
[bridge] Video ...
[bridge] Audio ...
[bridge] Files ...
[bridge] Fetch ...
[bridge] RimeIme ...
[bridge] Dbase ...
```

`bridge` 是**模块容器**，`Video` 等挂在它下面（即 `bridge.Video`）。
而这个 `bridge` 容器**只在 loli 自己的 JS 运行时上下文里被提供**：

- loli 的 `base-ea6911e5.js` 里可见：`... Shell?Datas?require?bridge?jsapi ...`
  说明 loli 通过自己的 `require`/`bridge` 通路取模块
- PenBili 的框架**不提供这个通路**：`$falcon.__JSAPI` 只有 http/storage

**结论：原生模块注册到哪个模块容器，取决于框架（`js-framework` / `jsfm-nvue`）如何暴露，
而不是由 .so 自己决定。loli 的库只是把模块注册进 QuickJS 的模块表，
但 PenBili 的框架没有把这张表接到 `bridge` / `$falcon` 上。**

## 五、A 方案为什么走不通

| 环节 | 结果 |
|---|---|
| 替换 player 字节码 | ✔ 可行，接入点完全打通 |
| 编译模块字节码 | ✔ 可行，`qjsc_cvi` + MODULE 模式 |
| 导出短名符号 | ✔ 可行，a-zA-Z 全导出 |
| 加载 loli 的 .so | ✔ 可行，设备正常加载 |
| **从 JS 侧访问 loli 的 Video** | ✘ **不可行** —— 框架不暴露 |

前四步全部成功，卡在最后一步，而这一步**不是改包能解决的**，取决于框架如何桥接原生模块。

## 六、结论与后续

**A 方案（只改 JS 适配层）到此为止，不可行。**

要走完「PenBili 接口 + loli 播放器」，只剩 **B 方案**：写一个原生 `.so`，
注册名为 `player`，内部把 PenBili 的会话式调用翻译成 loli 的播放实现。

这正是之前分析出的「14 方法 0 匹配」的最终结论：
**必须在原生层做接口翻译，JS 层做不到。**

B 方案现在具备的有利条件（本轮全部验证过）：
- 设备端字节码编译链路完全可用（`qjsc_cvi`）
- 任意 appid 可安装、可加载自定义 .so
- ARM32 交叉编译可用（zig, glibc 2.23）
- loli 的 .so 依赖（libcurl/sqlite3）设备齐全

需要的额外工作：交叉编译一个 ARM32 `.so`，链接 `jqutil_dist` + `libquickjs`，
实现 `custom_init_jsapis` 并注册 `player` 模块。

## 七、设备状态

已回滚到可运行基线 `PenBili-redirect.2.0.3.amr`（推荐页正常）。

## 八、产物

| 路径 | 说明 |
|---|---|
| `build_a2.py` | A2 构建脚本（可切换 --source 换探测源） |
| `releases/port/PenBili-a2.4.0.*.amr` | 各次 A2 探测包 |
| `src/player_probe.js` | 探测/适配层源码 |
