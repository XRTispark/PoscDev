// 探针 v19：查明 config / VueGetter 的真实内容与正确用法
function log(m) { try { console.warn('[BRI] ' + m); } catch (e) {} }
log('v19 start');

function BasePage() {}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onShow = function () {};
BasePage.prototype.onHide = function () {};
BasePage.prototype.onUnload = function () {};

function App() { log('App ctor'); }
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;
App.prototype.onLaunch = function () {
  log('onLaunch');
};
App.prototype.onShow = function () { log('onShow'); };
App.prototype.onHide = function () {};
App.prototype.onDestroy = function () {};

var __helloComponent = {
  name: 'index',
  data: function () { return { msg: 'x' }; },
  render: function () { var h = this.$createElement || this._c; return h ? h('div', {}, 'x') : null; }
};

function __loadModuleDefault(path) {
  log('__loadModuleDefault("' + path + '")');
  return { default: __helloComponent, __esModule: true };
}

function showVal(label, v) {
  try {
    log(label + ' typeof=' + typeof v + ' name=' + (v && v.name ? v.name : '-'));
  if (v && typeof v === 'object') {
    var ks = [];
    for (var k in v) ks.push(k);
    log('  keys: ' + ks.join(','));
  }
  } catch (e) { log(label + ' err ' + e); }
}

function __loadPage(mod, name, cfg, pageId, getVue, options) {
  log('=== __loadPage ===');
  showVal('cfg', cfg);
  showVal('getVue', getVue);
  showVal('options', options);

  // cfg 的三个成员各有不同用法
  if (cfg) {
    showVal('cfg.config', cfg.config);
    showVal('cfg.Vue', cfg.Vue);
    try {
      log('cfg.Vue() => ' + typeof cfg.Vue());
    } catch (e) { log('cfg.Vue() err ' + e); }
  }
  try {
    log('getVue() => ' + typeof getVue());
  } catch (e) { log('getVue() err ' + e); }

  // 框架可能期望返回 { pageClass, component, ... }
  return { $pageName: name, $pageId: pageId, component: __helloComponent };
}

var __AppClazz = App;
try {
  $falcon.__AppClazz = __AppClazz;
  $falcon.__loadModuleDefault = __loadModuleDefault;
  $falcon.__loadPage = __loadPage;
} catch (e) {}
try {
  if (typeof globalThis !== 'undefined') {
    globalThis.__AppClazz = __AppClazz;
    globalThis.__loadModuleDefault = __loadModuleDefault;
    globalThis.__loadPage = __loadPage;
    globalThis.__pages = { 'pages/index/index': 'index' };
    globalThis.isSingleJsBundle = true;
  }
} catch (e) {}

log('registered');
export default __AppClazz;
export { __AppClazz, __loadModuleDefault, __loadPage, __helloComponent, BasePage };
