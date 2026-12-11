# A 路线实验记录（字节码依赖注入 / 原生模块通道）

> 时间：2026-11-13　设备 S6P　全部结论来自真机实测

## 起点

loli 能调用 `bridge.Shell.execAsync`，但同为侧载的我们拿不到。
字节码原子表对比给出唯一硬差异：

| | 原子表开头 |
|---|---|
| loli `tools_files.js.bin` | `[00]'tools_files.js'` `[01]'bridge'` `[02]'./base-2679ff94.js'` |
| 我方 `index.js.bin` | `[00]'index.js'` `[01]'PageIndex'` `[02]'RT'` |

loli 的 `[01]'bridge'` 是 **ES 模块的 external 依赖声明**。

## 实验与结论

### A3 — 包内相对路径 import 可用 ✅
`import __b from './bridge.js'` 编译通过、运行时被加载器正确解析。
→ **包内多模块 ES import 完全可用**，这是本路线的基础。

### A3 — 裸模块名编译失败 ❌
| 写法 | 结果 |
|---|---|
| `import b from 'bridge'` | 编译器读 `/tmp/bridge` 失败 |
| `import b from './bridge'` | 同上 |
| `import b from './bridge.js'` | ✅ 通过 |

**必须带 `.js` 后缀**。loli 那种裸名 `'bridge'` 只有官方打包器才能产出。

### A4/A5 — 全局对象全量枚举 ✅（重要发现）
之前只枚举 `$falcon`，漏了真正的全局对象。完整全局键：

```
WXEnvironment, $_Falcon, createInstance, console, __TIMER,
setTimeout, setInterval, clearTimeout, clearInterval,
requestAnimationFrame, cancelAnimationFrame,
__JSAPI, __MODULELOADER
```

- `__JSAPI` = http + storage（16 个），无 shell
- `__MODULELOADER` — 名字最像答案的

### A6/A7/A8 — 逐个排除 ❌

| 对象 | 结论 |
|---|---|
| `__MODULELOADER` | `typeof=object`，但 `getOwnPropertyNames` 为空、`for...in` 为空、原型仅 Object.prototype → **空对象** |
| `__MODULELOADER.require/load/get/resolve/...` | 12 个候选属性全部 `undefined` |
| `$_Falcon()` | `class constructors must be invoked with 'new'` |
| `new $_Falcon()` | 返回的就是 `$falcon` 本身（键完全相同） |
| `$falcon._modules` / `_serviceMap` | 空对象 |
| `$falcon.__JSAPI` | 同 `__JSAPI`，仅 http/storage |
| `weex` / `require` / `$$requireWeexModule` | 全部 undefined |

### A1/A2 — 复用 loli 已编译模块 ❌
把 loli 的 `tools_files.js.bin` 装进我方包当页面加载：

```
could not load module filename 'runtime-timers-09d92488.js'
could not load module filename 'tools_files.js'
```

loli 模块有完整的依赖链（app.js 依赖 4 个模块，index 另有依赖），
且加载器会**递归解析**，缺一个就整体失败。要复用得搬整套 45 个模块 + 配套条件。

## A 路线总判断

**已排除 8 条路径**，全部实测：

1. `bridge` 全局 — undefined
2. `weex` 全局 — undefined
3. `$$requireWeexModule`（全局/this/$root/$options）— 全 undefined
4. `$falcon.__JSAPI` — 仅 http+storage
5. `$falcon._modules`/`_serviceMap` — 空
6. `__MODULELOADER` — 空对象
7. `$_Falcon` — 即 `$falcon` 本身
8. 复用 loli 编译模块 — 依赖链断裂

**结论：`require` 的注入发生在框架的 C++ 加载器内部，不暴露给应用层 JS。**

loli 的 `bridge` 依赖能生效，是因为其模块由官方打包器产出、依赖声明格式被框架识别，
而这份识别逻辑在原生侧，JS 无法触碰。

## 仍然值得试的一条（未做）

**手工修改我方模块的字节码依赖表**，把 `bridge` 插进去（模仿 loli 的 `[01]'bridge'`），
再看框架加载时会不会因此注入 `require`。

可行性判断：中等偏低。因为 `require` 若由 C++ 侧按依赖表注入，
则依赖表写了就应该生效；但 A8 表明加载器对象完全不可见，
说明注入点可能在更底层（模块 eval 时的 scope 构造）。

要验证需先能手写 QuickJS 字节码（改原子表 + 调整偏移），成本较高。
