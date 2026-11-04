# S6P (CVI) 浏览器 Miniapp 重构计划

## 摘要

重写浏览器 Miniapp 的 JavaScript 源码为纯 ES5 语法，移除所有 ES6+ 特性（class/extends/import/export），不模拟任何运行时对象（`$falcon`、`bridge` 由设备注入），生成可在 S6P 词典笔上正常运行的 .amr 安装包。

## 当前状态分析

### 之前版本的三个致命缺陷

1. **破坏性正则清理** — `build_amr_fixed.py` 的 `clean_es6_syntax()` 将箭头函数、`.bind()`、`for...of/in` 替换为注释，直接破坏了有效代码逻辑
2. **虚假运行时模拟** — 创建了假的 `$falcon`、`bridge`、`console` 对象，覆盖了设备注入的真实对象，导致 `bridge.execShell` 返回 "模拟执行成功" 而非真实网络数据
3. **残留 ES6 语法** — App 定义仍使用 `class extends $falcon.App`（第 176 行），QuickJS 无法解析

### 工作应用的正确模式（来自 loli_cvi_v1.12.106.amr）

- `app.js.bin`（7023 字节）：入口，继承 `$falcon.App`，导入 BasePage
- `base-*.js.bin`（7551 字节）：BasePage 类，继承 `$falcon.Page`
- `index.js.bin`（20619 字节）：页面组件，含渲染函数和 `bridge` 调用
- `$falcon` 和 `bridge` 是设备运行时注入的全局对象，应用代码直接使用，不模拟
- manifest.json 为每个文件记录 size + md5

### 编译产物分析

- `dist/index.compiled.js`：vue-template-compiler 输出的渲染函数使用 `with(this){...}` 语法，本身就是 ES5 兼容的
- 脚本部分的方法体也全是 ES5（`var`、普通函数、无箭头函数）
- 唯一的 ES6 语法是第 2 行的 `export default {`

## 实施方案

### 步骤 1：重写页面组件为纯 ES5

**文件**: `src/index_page.js`（新建，替代 dist/index.compiled.js）

**做法**: 手动编写 Vue 组件选项对象，渲染函数从 vue-template-compiler 输出中提取，但去掉 `export default`，改为全局变量赋值

**关键改动**:
- `export default {` → `var __indexComponent = {`
- 保留 vue-template-compiler 生成的 `render()` 和 `staticRenderFns`
- 保留 `_compiled: true` 和 `_scopeId`
- 方法体已经是 ES5，无需改动
- `bridge.execShell` 直接使用设备注入的真实对象，不模拟

**内容结构**:
```javascript
var __indexComponent = {
  _compiled: true,
  _scopeId: 'data-v-browser',
  name: 'index',
  data: function() { return { ... } },
  computed: { displayUrl: function() { ... } },
  methods: { goHome: function() { ... }, fetchPage: function(url) { ... } },
  render: function() { with(this){ return _c('div', ...) } },
  staticRenderFns: []
};
```

### 步骤 2：重写基础页面类为纯 ES5

**文件**: `src/base_page_es5.js`（新建，替代 src/base-page.js）

**做法**: 用原型链继承替代 ES6 class/extends

**关键改动**:
- `class PageRes extends $falcon.Page` → 构造函数 + `Object.create($falcon.Page.prototype)`
- `class BasePage extends PageRes` → 同上
- `super()` → `ParentClass.call(this)`
- `export class BasePage` → `var BasePage`
- 移除 `Set`、`Map` 使用，改用数组
- 箭头函数 → 普通函数

### 步骤 3：重写应用入口为纯 ES5

**文件**: `src/app_entry_es5.js`（新建，替代 src/app.js）

**做法**: 用原型链继承替代 ES6 class extends $falcon.App

**关键改动**:
- `class App extends $falcon.App` → 构造函数 + 原型链
- `import { BasePage }` → 直接引用全局 `BasePage` 变量
- `export default App` → 全局变量赋值
- `globalThis['window']` → `var window = window || {}`
- 保留 `setViewPort`、`$falcon.useDefaultBasePageClass(BasePage)` 调用

### 步骤 4：编写样式为内联 JSON

**文件**: `src/styles_inline.js`（新建）

**做法**: falcon-ui 的 Vue 组件支持 `style` 选项，将 CSS 转为 JS 对象内联到组件中

**理由**: 避免单独加载 .less/.css 文件的复杂性，确保样式与组件一起加载

### 步骤 5：编写干净的构建脚本

**文件**: `build_amr_v2.py`（新建，替代 build_amr_fixed.py）

**做法**: 直接拼接 ES5 源文件，不做任何正则清理，不模拟运行时

**构建流程**:
1. 读取 `src/base_page_es5.js`
2. 读取 `src/index_page.js`
3. 读取 `src/app_entry_es5.js`
4. 用 vue-template-compiler 编译 .vue 模板（通过 Node.js 调用 compile_vue.js）
5. 将编译后的渲染函数注入到 `src/index_page.js` 中
6. 拼接为单个 `app.js.bin`
7. 从 `loli_cvi_v1.12.106.amr` 提取 `libs/libjsapi_bridge.so`
8. 复制 `icon.png` 作为 `ios_icon.png`
9. 生成 `manifest.json`（cert 包含所有文件的 size + md5）
10. 打包为 ZIP（.amr）

**关键区别**:
- 不调用 `clean_es6_syntax()` — 源文件本身就是 ES5
- 不创建假的 `$falcon`、`bridge`、`console` — 设备运行时提供
- 不使用 ES6 `class` 语法定义 App — 用原型链

### 步骤 6：编译渲染函数

**文件**: `compile_vue.js`（修改现有）

**改动**: 输出 `export default {` → 输出 `var __indexComponent = {`，使输出可直接用于步骤 1

## 文件变更清单

| 操作 | 文件路径 | 说明 |
|------|----------|------|
| 新建 | `src/base_page_es5.js` | ES5 版 BasePage（原型链继承） |
| 新建 | `src/index_page.js` | ES5 版页面组件（含渲染函数占位） |
| 新建 | `src/app_entry_es5.js` | ES5 版应用入口（原型链继承） |
| 新建 | `build_amr_v2.py` | 干净构建脚本（无正则清理、无模拟） |
| 修改 | `compile_vue.js` | 输出 `var __indexComponent` 替代 `export default` |
| 保留 | `src/pages/index/index.vue` | Vue 模板源文件（仅用于编译渲染函数） |
| 保留 | `icon.png` | 应用图标 |
| 删除 | `build_amr_fixed.py` | 有缺陷的旧构建脚本 |
| 删除 | `build_amr.py` | 旧构建脚本 |

## 假设与决策

| 假设 | 决策 | 依据 |
|------|------|------|
| QuickJS 支持执行 JS 源码（非仅字节码） | app.js.bin 写入纯文本 JS | 项目记忆明确记录"QuickJS 可执行源码" |
| `$falcon` 和 `bridge` 是设备注入的全局对象 | 不模拟，直接使用 | 工作应用字节码中引用这些全局变量 |
| falcon-ui Vue 组件支持内联 style | CSS 转为 JS 对象 | 减少 .css 文件加载复杂度 |
| 渲染函数是 ES5 兼容的 | 保留 vue-template-compiler 输出 | 检查确认 `with(this){...}` 语法 |
| `bridge.execShell(cmd, callback)` 是异步调用 | 保留现有调用模式 | index.compiled.js 第 113 行的模式 |

## 验证步骤

1. **语法检查**: 用 Node.js 执行 `node -c app.js.bin`（仅检查语法，不执行逻辑）
2. **ES6 检测**: 用 `grep` 搜索 `class \|extends \|export \|import \|=> \|const \|let ` 确认无 ES6 语法
3. **AMR 结构**: 解压验证包含 `app.js.bin`、`ios_icon.png`、`libs/libjsapi_bridge.so`、`manifest.json`
4. **MD5 校验**: 对比 manifest.json 中 cert 字段与实际文件
5. **设备安装**: `adb push` + `miniapp_cli install`
6. **运行验证**: 打开应用，检查是否黑屏，测试书签访问功能
