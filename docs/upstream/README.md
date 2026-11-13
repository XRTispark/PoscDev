# 上游 miniapp 参考代码（只读借鉴）

来源：<https://github.com/penosext/miniapp> 版本 **1.2.11**，许可证 **GPL-3.0**
（上游本身是 `langningchen/miniapp` 的分支）。

本目录只收**需要反复查阅的关键文件**，不是完整仓库。
完整仓库请自行 clone（本机 github.com 被 hosts 屏蔽，需走镜像）。

---

## falcon-api/ —— 设备运行时 API 的权威声明

| 文件 | 用途 |
|---|---|
| `falcon.d.ts` | **`$falcon` 完整类型定义**：`jsapi.storage`、`jsapi.http.request`、`navTo`、`on/off/trigger`、`closeApp` 等 |
| `base-page.js` | 页面基类：`onLoad` / `onShow` / `onHide` / `onUnload` / `onNewOptions` / `setTimeout` / `setInterval` / `release` |
| `app.js` | 应用入口：`$falcon.useDefaultBasePageClass(BasePage)` |
| `app.json` | 多页面配置格式（`pages` 映射 + `options.style.lessPaths`） |

**注意重点**：`base-page.js` 里 `setTimeout` / `setInterval` 是**页面级托管**的 ——
页面卸载时自动清理，这正是我们浏览器项目手写 `_work_build` 时反复踩坑的地方。

---

## native-template/ —— 原生扩展的编译模板（最有价值）

这是**从零编译一个 `libjsapi_*.so`** 的完整范式，补上了我们只能"从设备抠二进制"的空白。

### CMakeLists.txt 的三个关键设计

```cmake
# 1) 交叉编译器由环境变量注入，不写死
set(CMAKE_CXX_COMPILER "$ENV{CROSS_TOOLCHAIN_PREFIX}g++")
set(CMAKE_CXX_STANDARD 17)

# 2) 关键：不链接 QuickJS，让 JS_* 符号在运行时由宿主解析
target_link_libraries(${LIB_NAME} PRIVATE ${MID_LIB_NAME}
    ${CURL_LIBRARY} ${SQLITE_LIBRARY} -Wl,-unresolved-symbols=ignore-all)

# 3) 词库用 iconv 在编译期转码并生成头文件（避免运行时读文件）
add_custom_command(OUTPUT rawdict_data.hpp
    COMMAND iconv -f UTF-16 -t UTF-8 rawdict_utf16_65105_freq.txt -o rawdict_utf8.txt ...)
```

### 模块注册范式（`JSAPI.cpp`）

```cpp
static int module_init(JSContext *ctx, JSModuleDef *m) {
    auto env = JQModuleEnv::CreateModule(ctx, m, "langningchen");
    env->setModuleExport("IME",  createIME(env.get()));
    env->setModuleExport("Shell", createShell(env.get()));
    env->setModuleExportDone(JS_UNDEFINED, exportList);
    return 0;
}
extern "C" JQUICK_EXPORT void custom_init_jsapis() {
    registerCModuleLoader("langningchen", &langningchen_module_load);
}
```

JS 侧用法：`import { IME, Shell } from 'langningchen'`

### IME/ —— 自带词库的输入法实现

**这是 `输入法修复说明.md` 里说"另一个工作量级"的那件事的现成答案。**

| 文件 | 内容 |
|---|---|
| `IME.cpp` | 用内置 `RAWDICT_DATA`（rawdict_utf16_65105_freq.txt，3.4MB）建拼音词典；SQLite 存用户词频 |
| `IME.hpp` | `Candidate { pinyin, hanZi, freq }` 结构 |
| `JSIME.cpp` | 暴露为 JS：`getCandidates` / `splitPinyin` / `updateWordFrequency` / `initialize` |

词库落在 `/userdisk/database/langningchen-ime.db`，表 `ime_dict(pinyin, hanZi UNIQUE, freq)`。

### Shell/ —— 执行 shell 命令

`JSShell::exec` 是异步 Promise（`SetProtoMethodPromise` + `info.post()`），
同步方法用 `SetProtoMethod` + `info.GetReturnValue()`。

### Fetch.cpp —— libcurl 封装

支持流式（SSE `data: ` 前缀解析）、取消（`CURLOPT_XFERINFOFUNCTION`）、自定义 method/header。
`SSL_VERIFYPEER` / `VERIFYHOST` 都设为 0（设备环境自签名）。

---

## tools-build.sh + workflow —— 构建流程

| 步骤 | 说明 |
|---|---|
| `cmake -S jsapi -B jsapi/build` | 编原生库 |
| `cp build/libjsapi_langningchen.so ui/libs/` | 放进 UI 目录 |
| `pnpm -C ui package` → `aiot-cli -c -q -p` | 出 amr（注意 `-c` 压缩 + `-q` 量化 + `-p` 打包） |
| 产物 | `ui/800*.amr`，再复制成 `dist/miniapp-<工具链名>.amr` |

CI 里对 `node_modules/aiot-vue-cli` 打了一串 `sed` 补丁（适配 Vue 3 / `@vue/compiler-sfc`），
说明官方 `aiot-cli` 默认只支持 Vue 2 —— 这也是我们浏览器项目当年手搓打包脚本的原因之一。

---

## 设备与工具链对应（来自 4 个 workflow）

| 设备 | 工具链 |
|---|---|
| **S6P（我们的 CVI 目标）** | `armv7-eabihf--glibc--stable-2018.11-1.tar.bz2`（70.4 MB） |
| X5 | 同上 |
| X7 | `aarch64--glibc--stable-2018.11-1.tar.bz2` |
| A6P | `armv7-eabihf--uclibc--bleeding-edge-2018.11-1.tar.bz2` |
| P5 | `aarch64--glibc--stable-2018.11-1.tar.bz2` |

配套的 `S6PversionInfo.tar.gz`（741 KB）含设备上的 `libcurl.so` + `libsqlite3.so` + 头文件，
**这是交叉编译必需的**，因为设备官方库版本必须匹配。

### 拉取命令（github.com 被屏蔽时用镜像）

```bash
# 工具链（70MB）
curl -L -o armv7.tar.bz2 \
  https://ghproxy.net/https://github.com/penosext/Cloudpan/releases/download/toolchains/armv7-eabihf--glibc--stable-2018.11-1.tar.bz2

# 设备依赖（741KB）
curl -L -o S6PversionInfo.tar.gz \
  https://ghproxy.net/https://github.com/penosext/Cloudpan/releases/download/PenS6Pro/S6PversionInfo.tar.gz

tar -xjf armv7.tar.bz2 -C jsapi/toolchains/
tar -xzf S6PversionInfo.tar.gz -C jsapi/    # -> jsapi/lib + jsapi/include
```

`S6PversionInfo.tar.gz` 已下载到 `vendor/miniapp-upstream/_versioninfo/`，
工具链因网络过慢未完成，需要时请重试。

---

## 与我们现有实现的差异对照

| 我们 | 上游 | 结论 |
|---|---|---|
| 手工拼 ZIP + 写 manifest（`build_amr_v2.py`） | `aiot-cli -c -q -p` 自动产出 | 我们在重新实现官方 CLI |
| VuE 2 → 手写 ES5 → 单 bundle | Vue 3 + TS + rollup，`single-js-bundle: false` | 上游支持多 JS 分片 |
| 逐版本 `rebuild_XXX.py` | 一套 `build.sh` 打全部版本 | 上游靠版本号一致性校验，不靠脚本分叉 |
| 从设备抠 `libjsapi_bridge.so` | `jsapi/` 源码重编 | **上游可改可补方法** |
| `require("Spell")`，缺 7 个方法 | `import { IME } from 'langningchen'`，API 不同 | 不能直接替换，需 API 适配 |

---

## 使用注意

1. 本目录代码为 **GPL-3.0**，借鉴到自己的项目会造成许可证传染，请评估后再复制。
2. `IME/` 的 `rawdict_data.hpp` 是**编译期生成**的，仓库里没有，需要 `rawdict_utf16_65105_freq.txt`（在上游 `jsapi/` 根目录）。
3. `CMakeLists.txt` 依赖 `jsapi/lib` 与 `jsapi/include`（即 `S6PversionInfo.tar.gz` 的内容），不在源码仓库中。
