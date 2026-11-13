# S6P / CVI 应用开发模板

> **本模板已在设备上实测跑通**：编译 → 打包 → 安装 → 显示 "Hello qjsc"。
> 不依赖 node / pnpm / aiot-cli / Linux / GitHub。

---

## 一、目录结构

```
myapp/
├── app.js                     # App 入口（必须）
├── pages/
│   └── index/
│       └── index.js           # 首页组件（必须）
├── build.py                   # 编译+打包脚本
└── qjsc20200705.exe           # 编译器（从 vendor/aiot-qjsc 复制）
```

---

## 二、app.js 模板

```js
// ===== 基础页面类 =====
class PageRes extends $falcon.Page {
  constructor() { super(); this.falconOnTokens = []; }
  on(n, c) { var t = $falcon.on(n, c); this.falconOnTokens.push([t, n]); return t; }
  off(n, c) { $falcon.off(n, c); }
  release() { this.falconOnTokens = []; }
}

class BasePage extends PageRes {
  constructor() { super(); }
  onLoad(o) {}
  onShow() {}
  onHide() {}
  onUnload() { this.release(); }
  beforeVueInstantiate() {}
}

// ===== App =====
class App extends $falcon.App {
  constructor() { super(); }
  onLaunch(options) {
    super.onLaunch(options);
    try { this.setViewPort(170); } catch (e) {}
    console.warn('[B] launch done');
  }
  onShow() { super.onShow(); }
  onHide() { super.onHide(); }
  onDestroy() { super.onDestroy(); }
}

// ===== meta —— 缺了它框架不建 Vue，页面永远黑屏 =====
App.meta = {
  pages: { index: 'pages/index/index.js' },
  props: {},
  options: { style: { lessPaths: ['styles'] } }
};
App.meta.isSingleJsBundle = false;

// ===== 挂载点：必须是 $falcon.__AppClazz =====
$falcon.__AppClazz = App;

// ===== 模块加载器：必须 async，返回 mod.default =====
$falcon.__loadModuleDefault = async function (fileName) {
  var mod = await import('./' + fileName + '.js');
  return mod.default;
};

console.warn('[B] app.js ready');
```

**注意**：不要调用 `$falcon.useDefaultBasePageClass(...)`，它会报
`DefauBasePageClass must extend from $falcon.App`（实测）。

---

## 三、pages/index/index.js 模板

```js
// 内联 BasePage（避免模块解析问题）
class PageRes extends $falcon.Page {
  constructor() { super(); this.falconOnTokens = []; }
  on(n, c) { var t = $falcon.on(n, c); this.falconOnTokens.push([t, n]); return t; }
  off(n, c) { $falcon.off(n, c); }
  release() { this.falconOnTokens = []; }
}
class BasePage extends PageRes {
  constructor() { super(); }
  onLoad(o) {}
  onShow() {}
  onHide() {}
  onUnload() {}
  beforeVueInstantiate() {}
}

// ===== 组件选项 =====
var script = {
  name: 'index',
  data: function () { return { msg: 'Hello', n: 0 }; },
  mounted: function () { console.warn('[B] mounted'); },
  methods: {
    tap: function () { this.n++; console.warn('[B] tap ' + this.n); }
  }
};

// ===== 样式（key 对应 staticClass）=====
var style_0 = { '_': {
  root:  { width: '100%', height: '100%', backgroundColor: '#0d1b2a',
           display: 'flex', flexDirection: 'column',
           paddingTop: '20px', paddingLeft: '20px' },
  title: { fontSize: '26px', color: '#ffffff', height: '40px' },
  count: { fontSize: '22px', color: '#41b883', height: '34px' },
  btn:   { width: '200px', height: '56px', backgroundColor: '#5a8dee',
           marginTop: '20px', display: 'flex',
           alignItems: 'center', justifyContent: 'center' },
  btnText: { fontSize: '22px', color: '#ffffff' }
} };

// ===== Vue 2 渲染函数 =====
var render = function () {
  var _vm = this;
  var _h = _vm.$createElement;
  var _c = _vm._self._c || _h;

  return _c('div', { staticClass: ['root'] }, [
    _c('text', { staticClass: ['title'] }, [_vm._v(_vm._s(_vm.msg))]),
    _c('text', { staticClass: ['count'] }, [_vm._v('count = ' + _vm._s(_vm.n))]),
    _c('div', {
      staticClass: ['btn'],
      on: { click: function () { _vm.tap(); } }
    }, [
      _c('text', {
        staticClass: ['btnText'],
        on: { click: function () { _vm.tap(); } }   // 点击不冒泡，子元素也要绑
      }, [_vm._v('TAP +1')])
    ])
  ]);
};

var staticRenderFns = [];

// ===== 补齐组件必需字段 =====
var _exports = script;
_exports.render = render;
_exports.staticRenderFns = staticRenderFns;
_exports._compiled = true;            // 缺它 Vue 会当未编译模板
_exports._scopeId = 'data-v-min';
_exports.themes = {};
_exports.style = Object.assign({}, style_0['_']);
_exports.__file = 'pages/index/index.js';

var IndexComponent = _exports;

// ===== 页面类：default 导出必须是 Page 子类 =====
class PageIndex extends BasePage {
  constructor() { super(); }
  onLoad(options) {
    super.onLoad(options);
    this.setRootComponent(IndexComponent);   // ← 挂载点
  }
}

export { PageIndex as default };
```

---

## 四、编译脚本 build.py

```python
import os, sys, json, zipfile, hashlib, subprocess, re

ROOT = os.path.dirname(os.path.abspath(__file__))
QJSC = os.path.join(ROOT, 'qjsc20200705.exe')
APPID = '8001793430497111'
VERSION = '1.0.0'
APPNAME = 'myapp'


def compile_module(js_path, out_bin):
    """用 qjsc 编译单个 js 模块 -> .js.bin"""
    d = os.path.dirname(js_path)
    name = os.path.basename(js_path)
    cfile = js_path + '.c'
    cname = 'qjsc_' + name.replace('.', '_').replace('-', '_')

    r = subprocess.run([QJSC, '-m', '-N', cname, '-o', cfile, '-c', name],
                       cwd=d, capture_output=True)
    if r.returncode != 0 or not os.path.exists(cfile):
        raise SystemExit('编译失败: %s\n%s' % (name, r.stderr.decode('utf-8', 'replace')))

    txt = open(cfile, encoding='utf-8', errors='replace').read()
    m = re.search(r'const uint8_t\s+\w+\[\d+\]\s*=\s*\{(.*?)\};', txt, re.S)
    vals = [int(x, 16) for x in re.findall(r'0x([0-9a-fA-F]{2})', m.group(1))]
    data = bytes(vals)
    open(out_bin, 'wb').write(data)
    os.remove(cfile)
    print('  %-32s %d B' % (name, len(data)))
    return data


def main():
    files = {}
    print('编译:')
    files['app.js.bin'] = compile_module(os.path.join(ROOT, 'app.js'),
                                         os.path.join(ROOT, 'app.js.bin'))
    files['index.js.bin'] = compile_module(os.path.join(ROOT, 'pages', 'index', 'index.js'),
                                           os.path.join(ROOT, 'index.js.bin'))

    cert = {k: {'size': len(v), 'md5': hashlib.md5(v).hexdigest()} for k, v in files.items()}
    manifest = {
        'appName': APPNAME, 'version': VERSION, 'appid': APPID, 'icon': '',
        'quickjs': {'version': '20200705', 'bigNum': False},
        'cert': cert,
    }
    out = os.path.join(ROOT, '%s.%s.amr' % (APPNAME, VERSION))
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('manifest.json', json.dumps(manifest, indent=2, ensure_ascii=False))
        for k, v in files.items():
            z.writestr(k, v)
    print('\n输出: %s (%d B)' % (out, os.path.getsize(out)))


if __name__ == '__main__':
    main()
```

---

## 五、部署与验证

```bash
adb push myapp.1.0.0.amr /tmp/a.amr
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli uninstall <appid>"
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/a.amr"
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli start <appid>"
```

抓屏验证：

```bash
adb shell "cat /dev/fb0 > /tmp/s.raw"
adb pull /tmp/s.raw .
python tools/device/fb_to_png.py s.raw out.png 90
```

日志：

```bash
adb shell "cat /userdata/applog/YD_PEN_APP.log"
```

---

## 六、必须记住的约定（每条都实测过）

| # | 约定 | 后果 |
|---|---|---|
| 1 | 必须用 `vendor/aiot-qjsc/qjsc20200705.exe` | 官方 quickjs 产出 v2 字节码，设备读不了 |
| 2 | 编译必须加 `-m` 且 cwd 在文件目录、用相对路径 | 否则 atom 表里没有模块名，或变成绝对路径 |
| 3 | `App.meta.pages` 不可缺 | 缺失时 App 生命周期正常但 **Vue 永不创建，黑屏** |
| 4 | 必须 `$falcon.__AppClazz = App` | 挂 `globalThis` 不生效 |
| 5 | `__loadModuleDefault` 必须 `async` 且返回 `mod.default` | 返回模块对象会导致 `prototype of undefined` |
| 6 | 页面 default 导出必须是 **Page 子类** | 导出组件对象 → mounted 不触发 |
| 7 | `onLoad` 里调 `setRootComponent(组件)` | 这是唯一的挂载点 |
| 8 | 组件要补齐 `render/staticRenderFns/_compiled/_scopeId/themes/style/__file` | 缺 `_compiled` 会被当未编译模板 |
| 9 | 必须 `class extends`，不能 `X.call(this)` | 报 `class constructors must be invoked with 'new'` |
| 10 | 不要调 `useDefaultBasePageClass` | 报 `DefauBasePageClass must extend from $falcon.App` |
| 11 | 点击不冒泡 | div 和其 text 子元素都要绑 `@click` |
| 12 | `console.log` 不落盘，只有 `console.warn` 进日志 | 调试用 warn |

---

## 七、设备能力速查

| 能力 | 用法 |
|---|---|
| 视口 | `this.setViewPort(170)`（本机 PineApple V0，170×560） |
| 屏幕 | 逻辑 170×560，direction=270 |
| 网络 | `$falcon.jsapi['http.request']`，返回 `{"result":"..."}` 需解包 |
| 存储 | `$falcon.jsapi.storage.getStorage/setStorage` |
| 下载 | `$falcon.jsapi.http.downloadFile` |
| 组件 | 只有 `div` / `text` / `image`，无 canvas |

**没有 `fs` 模块**，`/etc/miniapp/resources/framework/js_modules/` 只有
`events` / `qjs-dbus` / `util`。
