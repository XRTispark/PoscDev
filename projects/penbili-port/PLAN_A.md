# A 方案执行记录：player 适配层

> 时间：2026-11-08　目标 appid `8002026091900005`

## 一、本轮已打通的（真实突破）

### 1. 设备端字节码编译器支持模块名

设备 `__loadPage` 是按**模块名**查找文件的。原版 `player-13790b74.js.bin` 的
atom[0] 就是模块名 `player-13790b74.js`。

之前 `qjsc_cvi` 把 filename 硬编码成 `app.js`，导致设备报：

```
ReferenceError: could not load module filename 'player-13790b74.js'
```

**修法**：`qjsc_cvi` 增加第 3 个参数作为模块名，并用 **`JS_EVAL_TYPE_MODULE`** 编译：

```c
JS_Eval(ctx, src, len, modname, JS_EVAL_TYPE_MODULE | JS_EVAL_FLAG_COMPILE_ONLY)
```

产物头部立刻对上原版结构：

```
01 2f 24 "player-13790b74.js" 0c "player" 08 "_log" ...
```

### 2. 压缩名导出问题

`index.js`（已压缩）通过 ES module 短名引用 player，设备报：

```
SyntaxError: Could not find export 'b' in module 'player-13790b74.js'
```

**修法**：适配层把 `a-z`、`A-Z` 全部导出并指向同一对象。

### 3. 应用骨架恢复

替换 player 后应用从**黑屏(847B)** 恢复到**正常渲染(7473B)**，界面可见左侧导航 + “暂无内容”。
说明 A 方案的**接入点已完全打通**：`player-*.js.bin` 可以被任意替换，应用不会崩。

---

## 二、卡点：拿不到 loli 的 Video 模块

适配层在模块作用域里探测结果：

| 尝试 | 结果 |
|---|---|
| `typeof bridge` | `undefined` |
| `globalThis.bridge` | `undefined` |
| `typeof require` | `undefined` |
| `$falcon` | **object**，29 个键（eventMap/_uniqueId/util/_pageMap/_modules/_serviceMap/App/Page/__NAVIGATOR/__JSAPI/jsapi/env/navTo…） |
| `$falcon.jsapi` | object，16 键，但**只有 http./storage.** 等，**没有 bridge** |
| `$falcon._modules` | object，**0 键**（空） |

**根因**：原生模块是由**各自的 .so 注册的**。

- PenBili 的 `libjsapi_player.so` 注册名 → `player`
- PenBili 的 `libjsapi_httpjson.so` 注册名 → `httpjson`
- loli 的 `libjsapi_bridge.so` 注册名 → `Video` / `Audio` / `Files` / `Shell` / `Fetch` / `Datas` / `RimeIme`

要拿到 `Video`，**必须换成 loli 的 `.so`**。而一旦换掉 `player.so`，
PenBili 的 `require('player')` 就失效 —— 这正是之前分析出的根本矛盾：

> PenBili 需要 14 个方法（openSession/open/pause/seek/stop/release/pauseRender/
> resumeRender/writeDm/redraw/info/download/downloadStatus）
> loli 的 Video 提供 30 个方法，但**没有一个同名**（是 playAudio/seekAudio/
> setRenderRect/setRenderViewport/setRotate…）

单靠"改 JS 适配层"无法跨越，因为 JS 侧根本拿不到 Video 对象。

---

## 三、可行的收口方案

要让适配层真的能调用 loli 播放器，只有两条路：

### 方案 A2（推荐）：删除 PenBili player.so，只保留 loli bridge.so

```
libs/libjsapi_bridge.so     ← loli（注册 Video/Audio/...）
libs/libjsapi_httpjson.so   ← PenBili（网络）
（移除 libjsapi_player.so）
```

此时 `require('player')` 会失败，但 **loli 的 `Video` 会在由 bridge.so 注册后可见**。
适配层改为通过 `$falcon._modules['Video']`（或 loli 自身暴露方式）拿对象。

**需要先验证**：换库后 `$falcon._modules` 是否出现 `Video` 键。
上一轮已验证 loli 的库能被**任意 appid 加载**（`dynamic_load_jsapi .../libjsapi_bridge_*.so`），
所以这一步有基础。

### 方案 A3：保留 player.so，另加 loli bridge.so，靠改名兜底

之前已验证：loli 库中 `Video` 注册表可等长改名成 `player`（6 字节改写）。
但改名后接口仍是 loli 的，`require('player').openSession` 依然不存在。

---

## 四、本轮产物

| 路径 | 说明 |
|---|---|
| `tools/qjsc_cvi.c` | 增加模块名参数 + MODULE 模式 |
| `build_player.py` | 只替换 `player-*.js.bin`，其余保持原包（一键编译+打包+安装） |
| `src/player_probe.js` | 导出 a-zA-Z 全集的探针/适配层 |
| `releases/port/PenBili-redirect.2.0.3.amr` | **可运行基线**（已恢复安装） |

## 五、下一步（待确认后执行）

1. 打一个包：**移除 `libjsapi_player.so`，加入 loli `libjsapi_bridge.so`**
2. 装上看 `$falcon._modules` 里是否出现 `Video`
3. 若可见 → 适配层调 `Video.play(path, rect, rotate)`；横屏由 loli 原生处理
   （这正是解决"横屏起播失败"的关键：loli 有 `setRotate` + `transpose=2` 成熟逻辑，
   而 PenBili 靠 JS 算 transpose，横屏时算错）
4. 若不可见 → 转 B（重写 player 层），字节码编译链路已完全打通
