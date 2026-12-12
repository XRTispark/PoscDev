# .amr 包格式规范 & 打包约束

> 依据：99 个官方包（`pstoredownload/`，6691 个受签文件）交叉验证 + PStore 自身安装包 1.2.4。
> 校验工具：`tools/rebuild/amr_lint.py`（101/101 通过，且能准确报错）。

---

## 一、manifest.json 结构

```jsonc
{
  "appName":  "学习计划",          // 必填
  "version":  "1.2.4",             // 必填
  "appid":    "8001782559140681",  // 必填
  "icon":     "icon.png",          // 可选，指向包内图片
  "quickjs":  { "version": "20200705", "bigNum": false },  // 可选
  "props":    { ... },             // 可选，见下
  "meta":     { "otaVersion": "1.3.5" },   // 可选
  "single-js-bundle": true,        // 可选，单文件 app.js 时用
  "cert": {                        // 必填
    "app.js.bin": { "size": 3495, "md5": "c7962d80..." }
  }
}
```

### 字段实测分布（99 包）

| 字段 | 出现 | 说明 |
|---|---|---|
| `appName` / `version` / `appid` / `cert` | 99/99 | 真·必填 |
| `icon` | 97/99 | 有 2 个官方包 `icon` 指向的文件不存在，说明设备侧容错 |
| `quickjs` | 95/99 | 4 个老包为 `null` 或缺失 —— **不是必填** |
| `props` | 22/99 | 绝大多数包不需要 |
| `meta` | 4/99 | QVGA 时代遗留，`otaVersion` |
| `single-js-bundle` | 1/99 | 恐龙跳跃专用 |

### props 允许的键（22 个包的实际并集）

```
supportUnInstall  addDesktop  Preload  Bootup  desc
supportCleanUp    cleanUpThreshold  hidden  showInList
```

- `addDesktop` 是个 32 键的对象（各平台布尔开关：`almond_platform`、`apollo_platform`…）
- `Bootup: ["index"]` 表示开机自启页（AI助手、斗地主、背单词等 6 个包用）
- `Preload` 实测全部为 `false`

---

## 二、cert 是逐文件 MD5 清单

`cert` 覆盖**除 `manifest.json` 外全部文件**，结构固定为：

```json
"相对路径": { "size": 8507, "md5": "c7962d809d862c6a1a2b8e810da1501c" }
```

实测：99 个包的 cert 与包内文件 **100% 一致**（size + md5 全对），
6691 个受签文件无一例外。PStore 自己的包 95 个受签文件、`icon.png` 未受签
（lint 会提示"未受签文件"，属正常）。

**这就是最容易踩的坑**：改了任何文件（哪怕只改 `.so` 一个字节、重编译了 js），
必须同步重算 `size` 和 `md5`，否则设备装不上。仓库里 `tools/rebuild/rebuild_*.py`
一系列脚本干的就是这件事。

---

## 三、⭐ 最大发现：不必编译字节码

我们此前的假设是「必须用 `qjsc20200705` 编出 `0x01` 字节码」。
但 99 个官方包里 **27 个直接用纯文本 `app.js`**，压根没有 `.js.bin`：

| 应用 | appid | app.js 大小 | 备注 |
|---|---|---|---|
| 割绳子 | 8001690000000071 | 899 KB | 308 个文件 |
| Swampy | 8001795268702002 | 554 KB | 833 个文件 |
| A笔上天气pro | 8001314093182375 | 340 KB | |
| life-restart | 9002000869905603 | 2.17 MB | |
| 笔上诈骗模拟器 | 8001865309001005 | 1.71 MB | |
| 文件传输助手 | 8001801000000007 | 195 KB | |
| 恐龙跳跃 | 8001891010070001 | 179 KB | `single-js-bundle: true` |
| 豆包 / 今日头条 / 番茄小说 | … | ~1 KB | 只做页面路由 |

其余 72 个包用 `.js.bin`，首字节全部是 `0x01`（73 个 .js.bin 无一例外）。

**结论：运行时两种都吃。** 纯 JS 包还有额外好处 —— 源码直接可读、可直接改、无编译环节。
我们之前卡在"字节码版本 1 vs 2"上的问题，对新建项目其实可以整条绕开。

### 入口约定（从纯 JS 包读出）

```js
class App extends $falcon.App {
  onCreate() { super.onCreate(); }
  onHide()    { super.onHide(); }
  onDestroy() { super.onDestroy(); }
}
const App$1 = App;

App$1.meta = {
  pages: { index: "pages/index/index.vue", ... },
  options: { style: { lessPaths: ["styles"] } }
};
App$1.meta.name = '元素周期表';
App$1.meta.version = '1.2.1';
App$1.meta.isSingleJsBundle = false;

$falcon.__AppClazz = App$1;
$falcon.__loadModuleDefault = async function (fileName) { ... };
$falcon.__KEYFRAMES = [ ... ];   // 动画关键帧，编译期注入
```

三个必须赋值的全局：`__AppClazz`、`__pages`（可选）、`__loadModuleDefault`。
页面用 `import('./pages/xxx.js')` 动态加载，`page.js` 里是 `class Page extends $falcon.Page`。

---

## 四、zip 打包细节

- 压缩方式：**deflate**（PStore 自身包可见 `PK\x03\x04\x14\x00\x08\x08`，bit 3 flag 表示流式）
- 路径分隔符：`/`，不能用反斜杠（lint 会报错）
- `manifest.json` 放第一个条目
- 文件必须全部列进 `cert`，`manifest.json` 自己不进 cert

---

## 五、原生能力地图（45/99 包带 .so）

内置 `libjsapi_*.so` 的模块，按出现次数：

| 库 | 次数 | 用途 |
|---|---|---|
| `libjsapi_fileshare.so` | 176 | 文件分享 |
| `libjsapi_penguard.so` | 174 | 家长守护/权限 |
| `libjsapi_netfake.so` | 67 | 网络伪装 |
| `libjsapi_bridge.so` | 14 | 通用桥（最常用） |
| `libcurl.so` | 5 | HTTP |
| `libjsapi_twofinger.so` | 5 | 双指手势 |
| `libjsapi_fs` / `nkhttp` / `nkws` / `sqlite3` | 各 3 | 文件/HTTP/WebSocket/SQLite |
| `libjsapi_player` / `mikutap_audio` / `ai_reading` | 各 3 | 播放器/音频/AI 朗读 |

> 注：`fileshare`/`penguard`/`netfake` 计数高是因为它们同时按 `libs/`、`libs/arm/`、
> `libs/arm64/` 三份打包，实际应用数约 1/3。

35 个包用 `libs/arm/` + `libs/arm64/` 双架构；27 个包带 `assets/` 资源目录。

---

## 六、校验工具的用法

```bash
# 校验单个/一批
python tools/rebuild/amr_lint.py pstoredownload
python tools/rebuild/amr_lint.py mybuild.amr

# 只看统计
python tools/rebuild/amr_lint.py --stats pstoredownload
```

检查项：zip CRC、manifest 存在与可解析、必填字段、未知字段（warning）、
cert 每个文件的 size+md5、未受签文件（warning）、icon 指向、
`.js.bin` 首字节是否为 `0x01`、路径是否含反斜杠。

负向测试已验证：改 md5 → 报错；首字节改 0x02 → 报错；删 manifest → 报错。

---

## 七、给打包脚本的改造建议

现有 `tools/rebuild/build_probe_amr.py` 已经会生成 `cert`，方向对，但缺三件事：

1. **不校验产物** —— 加一步 `amr_lint.lint(out_amr)`，不合格直接失败
2. **icon 允许为空串** —— 官方包 icon 指向真实文件，空串会让桌面显示异常
3. **可以产出纯 JS 包** —— 加 `--plain-js` 选项，跳过 qjsc，直接 `app.js` 入库，
   省掉整个字节码编译链（27 个官方包证明这条路可行）

`single-js-bundle: true` 只在**万不得已**时用（官方 99 个里只有 1 个），它会让
`__loadModuleDefault` 走不同的加载路径。
