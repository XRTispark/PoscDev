# PenBili 播放器移植 —— 执行记录

> 时间：2026-11-07　设备：S6P（CVI cv182x / Buildroot / armv7l）
> 目标 appid：**`8002026091900005`**（= PenBili `8002026091900004` + 1）

---

## 一、突破：设备端字节码编译器（关键成果）

### 问题

`qjsc -c` 一律产出 `tag=0x02`（MODULE），而设备只接受 `tag=0x01`（FUNCTION_BYTECODE）。
强改首字节会破坏结构 → `SyntaxError: invalid atom index`。

### 解法：让设备自己编译

设备上有 `/usr/lib/libquickjs.so`（782,776 B，导出完整 QuickJS API），但没有编译器。
于是交叉编译一个小程序到设备上跑：

```
tools/qjsc_cvi.c  →  zig cc -target arm-linux-gnueabihf.2.23  →  ARM32 ELF (4.9KB)
                     ↓
设备 /tmp/qjsc_cvi 调用 libquickjs.so 的 JS_Eval + JS_WriteObject
                     ↓
                    tag=0x01 ✔
```

**关键细节**（每一条都是踩过的坑）：

| 坑 | 真相 |
|---|---|
| `zig` 交叉编译 | 用 `pip install ziglang`，无需管理员权限 |
| glibc 版本 | 必须指定 `-target arm-linux-gnueabihf.2.23`，否则要求 GLIBC_2.34（设备只有 2.23）|
| 运行时库缺失 | 需 `LD_LIBRARY_PATH=/usr/lib:/oem/YoudaoDictPen/output/libs`（`libquickjs.so` 依赖 `libyddal_base_log.so`）|
| **手写结构体崩** | 自己定义的 `JSValue`/签名会导致 `JS_Eval` 段错误；**必须用官方 `quickjs.h`** |
| flag | `JS_EVAL_TYPE_GLOBAL \| JS_EVAL_FLAG_COMPILE_ONLY` + `JS_WriteObject(..., JS_WRITE_OBJ_BYTECODE)` |

验证输出：

```
[8] bc=0x43158 size=63 tag=0x01     ← 正是设备需要的格式
```

### 构建命令

```bash
# 1) 交叉编译设备端编译器（只需一次）
zig cc -target arm-linux-gnueabihf.2.23 -Os \
  -I vendor/quickjs-win64/include/quickjs \
  -o projects/penbili-port/tools/qjsc_cvi \
  projects/penbili-port/tools/qjsc_cvi.c \
  libs/libquickjs_device.so

# 2) 构建 + 安装（自动推送编译器、设备端编译、拉回、打包、安装）
python projects/penbili-port/build_amr.py -v 2.0.4
```

---

## 二、已验证成功

| 步骤 | 结果 |
|---|---|
| 自定义 appid 安装 | ✅ `install: {"appid": "8002026091900005", "ret": 0}` |
| 设备端编译字节码 | ✅ `tag=0x01`，6000~6385 B |
| 自写 JS 被加载 | ✅ `console(8002026091900005).warn.0): [PROBE] app.js loaded` |
| loli 10.3MB 库挂载 | ✅ `dynamic_load_jsapi .../libjsapi_bridge_*.so` |
| **PenBili 原版在新 appid 跑通** | ✅ **`[bili] load rcmd ok n=20`（B 站接口正常拿到数据）** |

最后一条是决定性验证：把 PenBili 原版 `app.js.bin` 原样换成 appid `...005`，
**应用完整跑起来并成功调用 B 站推荐接口**。说明包结构、appid 替换、原生库加载全部正确。

---

## 三、未完成：自写 App 未被实例化

自写的 `app.js` 能被加载（`[PROBE] app.js loaded ok, App=function`），导出也齐备
（`__AppClazz=function loader=function indexComp=object`），但 **`onLaunch` 从未被调用**，
并伴随 `TypeError: not a function`（来自框架的 `_performAppLifeCycle`）。

结论：**falcon 框架的 App 实例化约定比 `__AppClazz` + `__loadModuleDefault` 两个全局符号更复杂**，
还有未识别的必要条件（框架里可见相关标识 `$_appInfo` / `_pageMap` / `_modules` / `$meta`）。

### 为什么不必再纠结这一点

因为**原版 PenBili 的 app.js 在新 appid 上能跑** —— 它已经满足全部约定。
自写 app.js 只是探针，不是目标。真正要移植的是**播放层**，而这在 `index.js` + `player-*.js` 里。

---

## 四、正确的下一步：在可运行的包上换播放层

```
现状（可运行）                     目标
PenBili 原版 @ appid ...005        同样可运行
├── app.js.bin        ✔ 框架约定满足    ├── app.js.bin        （不动）
├── base-page-*.js    ✔                ├── base-page-*.js    （不动）
├── index.js.bin      ✔ B 站接口可用     ├── index.js.bin       ← 播放调用改指向 bridge.Video
├── player-*.js       ✔ (但播不出)      └── libs/
└── libs/libjsapi_player.so  ← 播不了        ├── libjsapi_bridge.so ← loli 播放器（已能挂载）
                                            └── libjsapi_httpjson.so
```

两条具体做法：

**A. 字节级补丁（推荐先试）**
`player-*.js.bin` 里 `require('player')` 的原子名改成 `Video`，
再把 `player.open(...)` 改成 `bridge.Video.play(...)` 等价调用。
—— 纯字节替换，不重编字节码，风险最低。
但接口语义差异仍需适配（PenBili 是会话式，loli 是命令式，14 个方法 0 个匹配）。

**B. 重写 player 层并重编**
用 `tools/qjsc_cvi` 在设备上编译新的 `player.js`（现在这条链路已经完全打通），
内部把 `openSession/seek/pause` 翻译成 `bridge.Video.play/seekAudio/setRenderRect`。
—— 这是**首次具备可行性**：字节码编译问题已彻底解决。

---

## 五、产物清单

| 路径 | 说明 |
|---|---|
| `projects/penbili-port/tools/qjsc_cvi.c` | 设备端字节码编译器源码 |
| `projects/penbili-port/tools/qjsc_cvi` | 交叉编译产物（ARM32 ELF，4.9KB） |
| `projects/penbili-port/build_amr.py` | 一键构建（设备端编译 + 打包 + 安装） |
| `projects/penbili-port/src/` | app.js / index_page.js / base_page_es5.js |
| `releases/port/PenBili-redirect.2.0.3.amr` | **PenBili 原版换 appid 的可运行包（已验证跑通）** |
| `releases/port/PenBili-player.*.amr` | 自写 app 的实验包（JS 能加载，未实例化） |

## 六、环境备忘

```
ADB        E:\A DL\adb.exe（认证：adb shell auth，密码 125493）
zig        C:\Users\34784\AppData\Roaming\Python\Python314\site-packages\ziglang\zig.exe
设备库路径  /usr/lib:/oem/YoudaoDictPen/output/libs
字节码      tag=0x01 / QuickJS 2020-07-05 / 设备与 vendor/quickjs-win64 同版本
```
