# 上游 miniapp 仓库对照分析

> 对象：<https://github.com/penosext/miniapp>（`penosext/miniapp`，GPL-3.0）
> 抓取方式：本机 hosts 把 github.com 屏蔽到 127.0.0.1，改走 jsDelivr CDN + ghproxy 镜像。
> 上游本质是 `langningchen/miniapp` 的分支（README 与 git clone 地址仍指向原作者）。

---

## 一、它是什么

不是"打包脚本集合"，而是一个**完整的词典笔小程序开发框架**：

```
miniapp/
├── ui/          Vue 3 + TypeScript 的完整应用（13 个页面）
├── jsapi/       原生 C++ 扩展库源码（GPL-3.0）
├── tools/       build.sh（版本校验 + 交叉编译 + 打包）
└── .github/     4 个设备的 CI 构建矩阵
```

版本 1.2.11，appid `8001749644971193`，`single-js-bundle: false`（多 JS 打包，与我们不同）。

### 13 个页面（都是成品功能）

| 页面 | 能力 |
|---|---|
| `shell` | 命令行执行器（`Shell.exec`） |
| `fileManager` / `fileEditor` | 文件浏览 + **自研文本编辑器**（光标/选区/撤销/滚动全自己实现） |
| `softKeyboard` | 自带输入法键盘（走原生 `IME` 模块） |
| `ai` / `aiSettings` / `aiHistory` / `aiNav` | **完整 AI 对话客户端**（多轮、会话树、模型切换、余额查询） |
| `update` | 应用内自更新 |
| `deviceinfo` | 设备信息 |
| `misc` / `about` / `index` | 杂项、关于、首页 |

---

## 二、最有价值的部分：`jsapi/` 原生扩展

这是**你目前完全没有的东西**——你自己的 CVI 库是从设备里抠出来的二进制，
而这个仓库给了**可编译的原生扩展模板**。

### 构建机制（`jsapi/CMakeLists.txt`）

```cmake
add_library(jsapi_langningchen SHARED ${SOURCES})
target_link_libraries(jsapi_langningchen PRIVATE iot_sdk_lib
    ${CURL_LIBRARY} ${SQLITE_LIBRARY} -Wl,-unresolved-symbols=ignore-all)
```

关键点：
- **不链接 QuickJS**，靠 `-Wl,-unresolved-symbols=ignore-all` 让 `JS_*` 符号在运行时由宿主解析
- 依赖设备上的 `libcurl.so` / `libsqlite3.so`（从设备抓，`tools/getVersionInfo.sh` 自动完成）
- 产物 `libjsapi_langningchen.so` 放进 `ui/libs/`，随 amr 一起打包
- 模块注册：`custom_init_jsapis()` + `registerCModuleLoader("langningchen", ...)`

### 5 个原生模块

| 模块 | 方法 | 说明 |
|---|---|---|
| `Shell` | `initialize`, `exec` | 执行 shell 命令（异步 Promise） |
| `IME` | `initialize`, `getCandidates`, `splitPinyin`, `updateWordFrequency` | **自带词库的输入法**，用 `rawdict_utf16_65105_freq.txt`（3.4MB）+ SQLite 存用户词频 |
| `AI` | 21 个方法 | 会话树管理 + 流式生成（`publish("ai_stream", ...)`） |
| `ScanInput` | — | 扫描笔输入事件 |
| `Update` | — | 自更新 |

### 对你 InputMethod 困境的直接价值

你在 `docs/输入法修复说明.md` 里写道：

> 若要补齐这 7 个方法，需要 CVI 侧带 `SpellBridge` 的源码重编 `.so`，属于另一个工作量级。

**这个仓库就是这个工作量级的现成起点**——只不过它叫 `IME` 而不是 `Spell`，API 也不同：

| | 你的 `Spell`（缺失） | 上游 `IME` |
|---|---|---|
| 候选获取 | `search` / `searchT9` | `getCandidates(rawPinyin)` |
| 初始化 | `init` | `initialize()` |
| 词频学习 | 无 | `updateWordFrequency(pinyin, hanZi)` |
| 拼音切分 | 无 | `splitPinyin(rawPinyin)` |
| 词库 | rime（万向词库 34MB） | 内置 `rawdict` 3.4MB + SQLite |

结论：**不能直接替换**（API 不兼容，JS 侧要重写），但可以照它的 CMake + JQuick 模板，
把你需要的 `Spell` 接口实现出来。这是目前最短的路径。

---

## 三、构建矩阵：它支持 4 个设备

| workflow | 设备 | 工具链 |
|---|---|---|
| `build_for_S6P.yml` | **S6P（你的 CVI 目标机）** | `armv7-eabihf--glibc--stable-2018.11-1` |
| `build_for_x5.yml` | X5 | `armv7-eabihf--glibc--stable-2018.11-1` |
| `build_for_x7.yml` | X7 | `aarch64--glibc--stable-2018.11-1` |
| `build_for_a6p.yml` | A6P | `armv7-eabihf--uclibc--bleeding-edge-2018.11-1` |
| `build_for_p5.yml` | P5 | `aarch64--glibc--stable-2018.11-1` |

**S6P 用的就是 armv7 glibc 工具链**——和你换 `.so` 的思路一致，但它是从源码编出来的。

### 依赖下载地址（已验证可达）

| 资源 | 大小 | 状态 |
|---|---|---|
| `armv7-eabihf--glibc--stable-2018.11-1.tar.bz2` | 70.4 MB | 已开始下载 |
| `S6PversionInfo.tar.gz`（libcurl + libsqlite3 + 头文件） | 741 KB | ✅ 已下载 |

---

## 四、与现有工作区的关系

| 你的资产 | 上游对应 | 结论 |
|---|---|---|
| `libs/installed_cvi_*.so`（9.4MB，抠出来的） | `jsapi/` 源码重编 | 上游是**源码级**替代，但 API 不同 |
| `projects/browser-miniapp`（Vue 2 → ES5 → 手工打包） | `ui/`（Vue 3 + TS + aiot-vue-cli + pnpm） | 上游工具链成熟得多 |
| `projects/编译器工具`（Python 手搓打包） | `aiot-cli` | 上游用官方 CLI |
| `tools/rebuild/*.py`（逐版本重建脚本） | `build.sh`（一套脚本打全部版本） | 上游不需要逐版本脚本 |
| `install.sh` 安装命令 | README 的 `miniapp_cli install` | 一致 |

**最关键的差异**：你在**手工拼 ZIP + 写 manifest**，上游用 `aiot-cli -c -q -p` 自动产出。
你现有 `build_amr_v2.py` 的整套逻辑，本质是在重新实现 `aiot-cli`。

---

## 五、可行性判断

### 上游路线当前**不可直接使用**的原因

1. **需要 Ubuntu**：`build.sh` 是 bash，依赖 `cmake`/`make`/`iconv`/`pnpm`/`node`
2. **本机缺全部**：WSL 未安装、无 cmake/make/gcc/node/pnpm
3. **GitHub 被封**：hosts 屏蔽，需走镜像（已验证 ghproxy 可用）

### 但**部分可用**

| 用途 | 可行性 |
|---|---|
| 读 `ui/src/@types/falcon.d.ts` 补全设备 API 声明 | ✅ 立即可用 |
| 抄 `ui/src/base-page.js`（页面生命周期写法） | ✅ 立即可用 |
| 抄 `jsapi/CMakeLists.txt` 作原生扩展模板 | ✅ 立即可用 |
| 借用 `jsapi/src/IME/` 实现自己的输入法 | ✅ 需改 API 适配 |
| 直接跑 `build.sh` 出 amr | ❌ 需先装 Ubuntu/WSL + node + pnpm |

---

## 六、建议

**短期（今天就能做）**：
1. 把 `ui/src/@types/falcon.d.ts` 与 `base-page.js` 收进 `docs/upstream/`，作为设备 API 权威参考
2. 把 `jsapi/CMakeLists.txt` + `IME/` 收进 `docs/upstream/native-template/`，作为将来重编 `.so` 的模板

**中期（若要重编原生库）**：
1. 装 WSL2 Ubuntu
2. 用已验证的 ghproxy 地址拉工具链与 versionInfo
3. 以 `jsapi/` 为模板实现 `Spell` 缺失的 7 个方法

**不建议**：
- 直接迁移到上游的 Vue 3 + aiot-vue-cli 技术栈——你现在没有 node，迁移会先卡在环境上
