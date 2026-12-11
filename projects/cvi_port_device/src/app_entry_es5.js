// =====================================================================
// app.js —— 应用入口
// ---------------------------------------------------------------------
// 契约（loli / browser-miniapp 实跑成功）：
//   1. class App extends $falcon.App
//   2. App.meta = { pages, props, options }
//   3. $falcon.__AppClazz = App
//   4. $falcon.__loadModuleDefault = 按名加载页面模块
//   5. export default App
//
// 本模块不需要 -M（不直接用 bridge）。
// =====================================================================

import { B as BasePage } from './base-page.js';

class App extends $falcon.App {
  constructor() {
    super();
  }

  onLaunch(options) {
    super.onLaunch(options);
    console.warn('[cvi] onLaunch');

    try {
      this.setViewPort(960);
      console.warn('[cvi] setViewPort(960) ok');
    } catch (err) {
      console.warn('[cvi] setViewPort failed: ' + err);
    }

    $falcon.useDefaultBasePageClass(BasePage);
    console.warn('[cvi] useDefaultBasePageClass ok');
  }

  onShow() {
    super.onShow();
  }

  onHide() {
    super.onHide();
  }

  onDestroy() {
    super.onDestroy();
    console.warn('[cvi] onDestroy');
  }
}

try {
  if (typeof window === 'undefined') {
    const g = (typeof globalThis !== 'undefined') ? globalThis : this;
    g.window = {
      requestAnimationFrame: function (cb) { return setTimeout(cb, 16); },
      cancelAnimationFrame: function (id) { return clearTimeout(id); }
    };
  }
} catch (e) { }

try {
  if (typeof process === 'undefined') {
    const g2 = (typeof globalThis !== 'undefined') ? globalThis : this;
    g2.process = { env: { NODE_ENV: 'production' } };
  }
} catch (e) { }

const App$1 = App;

App$1.meta = {
  pages: {
    index: 'pages/index/index.vue'
  },
  props: {},
  options: {
    style: {
      lessPaths: ['styles']
    }
  }
};
App$1.meta.name = 'amr移植';
App$1.meta.version = '4.1.0';
App$1.meta.isSingleJsBundle = false;

$falcon.__AppClazz = App$1;

$falcon.__loadModuleDefault = async function (fileName) {
  console.warn('[cvi] loadModuleDefault: ' + fileName);
  try {
    const mod = await import('./' + fileName + '.js');
    console.warn('[cvi] loaded, default=' + (mod && mod.default ? 'yes' : 'no'));
    return mod.default;
  } catch (e) {
    console.warn('[cvi] load failed: ' + (e && e.message));
    return null;
  }
};

export default App$1;
