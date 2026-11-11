#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
最小验证：完全照搬 test(x7p 浏览器) 的包结构，只把内容换成 hello 页面。
目的：确认纯 .js 源码包到底能不能被设备加载。

结构与参考包一致（appid 8001779591038449 的 wpe4ydpv2）：
  app.js / base-page-<hash>.js / index.js  都是 .js 源码
"""
import os, json, hashlib, zipfile, subprocess, argparse

ROOT = r'E:\A CODING\LoliCVi'
OUT_DIR = os.path.join(ROOT, 'releases', 'apps')
ADB = r'E:\A DL\adb.exe'
APPID = '8001793132491307'
LIBS_PATH = '/oem/YoudaoDictPen/output/libs'

APP_JS = '''import { B as BasePage } from './base-page-bd62aef9.js';

class App extends $falcon.App {
  constructor() {
    super();
  }
  onLaunch(options) {
    super.onLaunch(options);
    console.log('[hello] onLaunch');
    try { this.setViewPort(960); } catch (e) {}
    $falcon.useDefaultBasePageClass(BasePage);
  }
  onShow() { super.onShow(); console.log('[hello] onShow'); }
  onHide() { super.onHide(); }
  onDestroy() { super.onDestroy(); }
}

var App$1 = App;
App$1.meta = {
  "pages": { "index": "pages/index/index.js" },
  "props": {},
  "options": { "style": { "lessPaths": ["styles"] } }
};
App$1.meta.name = 'hello';
App$1.meta.version = '1.0.0';
App$1.meta.isSingleJsBundle = false;

$falcon.__AppClazz = App$1;
$falcon.__loadModuleDefault = async function (fileName) {
  if (App$1.__pages && App$1.__pages[fileName]) {
    return App$1.__pages[fileName];
  } else {
    try {
      const pagePath = './' + fileName + '.js';
      let mod = await import(pagePath);
      return mod.default;
    } catch (e) {
      console.log(e.message, e.stack);
    }
  }
};

export default App$1;
'''

BASE_JS = '''class BasePage extends $falcon.Page {
  constructor() { super(); }
  onLoad(options) {
    super.onLoad(options);
    this.options = options;
    console.log('[hello] BasePage.onLoad');
  }
  onShow() {
    super.onShow();
    console.log('[hello] BasePage.onShow');
    if (this.$root && this.$root.onShow) this.$root.onShow();
  }
  onHide() { super.onHide(); if (this.$root && this.$root.onHide) this.$root.onHide(); }
  onUnload() { super.onUnload(); if (this.$root && this.$root.onUnload) this.$root.onUnload(); }
  beforeVueInstantiate(Vue) {
    try {
      Vue.prototype.$workspace = globalThis.$workspace;
      Vue.prototype.$appid = globalThis.$appid;
    } catch (err) { console.log(err); }
  }
}

export { BasePage as B };
'''

INDEX_JS = '''import { B as BasePage } from './base-page-bd62aef9.js';

var script = {
  name: 'index',
  data() {
    return { msg: 'HELLO S6P', n: 0 };
  },
  mounted() { console.log('[hello] index mounted'); },
  onShow() { console.log('[hello] index onShow'); },
  methods: {
    bump() { this.n = this.n + 1; }
  },
  render(h) {
    return h('div', {
      style: {
        width: '100%', height: '100%', backgroundColor: '#0d1b2a',
        display: 'flex', flexDirection: 'column',
        alignItems: 'center', justifyContent: 'center'
      }
    }, [
      h('text', { style: { fontSize: '30px', color: '#57ff57' } }, this.msg),
      h('text', { style: { fontSize: '16px', color: '#ffffff' } }, 'click count = ' + this.n),
      h('div', {
        style: { width: '200px', height: '50px', backgroundColor: '#415a77',
                 marginTop: '16px', display: 'flex',
                 alignItems: 'center', justifyContent: 'center' },
        on: { click: this.bump }
      }, [h('text', { style: { fontSize: '18px', color: '#ffffff' }, on: { click: this.bump } }, 'TAP ME')])
    ]);
  }
};

var style = {
  '.x': { width: '100%' }
};

export default { script, style };
'''


def md5(b):
    return hashlib.md5(b).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-v', '--version', default='1.0.0')
    ap.add_argument('--no-install', action='store_true')
    args = ap.parse_args()

    files = {
        'app.js': APP_JS.encode('utf-8'),
        'base-page-bd62aef9.js': BASE_JS.encode('utf-8'),
        'index.js': INDEX_JS.encode('utf-8'),
        'icon.png': open(os.path.join(ROOT, 'projects', 'browser-miniapp', 'icon.png'), 'rb').read(),
        'libs/libjsapi_bridge.so': open(os.path.join(ROOT, 'libs', 'installed_cvi_spell.so'), 'rb').read(),
    }

    manifest = {
        'appName': 'hello',
        'version': args.version,
        'appid': APPID,
        'icon': 'icon.png',
        'quickjs': {'version': '20200705', 'bigNum': False},
        'props': {},
    }
    manifest['cert'] = {n: {'size': len(d), 'md5': md5(d)} for n, d in files.items()}
    files['manifest.json'] = json.dumps(manifest, indent=2, ensure_ascii=False).encode('utf-8')

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, 'hello-js.%s.amr' % args.version)
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(files):
            z.writestr(n, files[n])
    print('built:', out, '%.2f MB' % (os.path.getsize(out) / 1024 / 1024))

    if args.no_install:
        return

    def adb(*a):
        p = subprocess.run([ADB, *a], capture_output=True, text=True,
                           encoding='utf-8', errors='replace', timeout=240)
        return (p.stdout or '') + (p.stderr or '')

    print(adb('shell', 'LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli uninstall %s' % (LIBS_PATH, APPID)).strip())
    print(adb('push', out, '/tmp/hello.amr').strip()[-80:])
    print(adb('shell', 'LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli install /tmp/hello.amr' % LIBS_PATH).strip())
    print(adb('shell', 'LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli start %s' % (LIBS_PATH, APPID)).strip())
    subprocess.run(['cmd', '/c', 'timeout', '/t', '6'], capture_output=True)
    logs = adb('shell', 'grep -a "\\[hello\\]" /userdata/applog/YD_PEN_APP.log | tail -15')
    print('--- hello logs ---')
    print(logs.strip() or '(none)')


if __name__ == '__main__':
    main()
