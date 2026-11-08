// 探针 v17：展开 __loadPage 的全部参数，并尝试返回 Page 实例
function log(m) { try { console.warn('[BRG] ' + m); } catch (e) {} }
log('v17 start');

function describe(v, depth) {
  depth = depth || 0;
  if (v === null) return 'null';
  if (v === undefined) return 'undefined';
  var t = typeof v;
  if (t === 'string') return 'str("' + v.substring(0, 50) + '")';
  if (t === 'number') return 'num(' + v + ')';
  if (t === 'boolean') return 'bool(' + v + ')';
  if (t === 'function') return 'fn(' + (v.name || '?') + ')';
  if (t === 'object') {
    var ks = [];
    try { for (var k in v) if (ks.length < 15) ks.push(k); } catch (e) { return 'obj<err>'; }
    if (depth > 1) return 'obj{' + ks.join(',') + '}';
    var parts = [];
    for (var i = 0; i < ks.length; i++) {
      var k = ks[i];
      var sub;
      try { sub = v[k]; } catch (e) { sub = '?'; }
      parts.push(k + '=' + describe(sub, depth + 1));
    }
    return 'obj{' + parts.join(' | ') + '}';
  }
  return t;
}

function BasePage() {}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onShow = function () { log('BasePage.onShow'); };
BasePage.prototype.onLoad = function () {};

function App() { log('App ctor'); }
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;
App.prototype.onLaunch = function () {
  log('onLaunch');
  try { this.setViewPort(960); } catch (e) {}
  try { $falcon.useDefaultBasePageClass(BasePage); log('BasePage ok'); } catch (e) { log('reg ' + e); }
};
App.prototype.onShow = function () { log('onShow'); };
App.prototype.onHide = function () { log('onHide'); };
App.prototype.onDestroy = function () { log('onDestroy'); };

var __helloComponent = {
  name: 'index',
  data: function () { return { msg: 'hello' }; },
  render: function () {
    var h = this.$createElement || this._c;
    if (!h) return null;
    return h('div', { style: { width: '100%', height: '100%', backgroundColor: '#123456' } },
             [h('text', { style: { fontSize: '24px', color: '#fff' } }, this.msg)]);
  }
};

function __loadModuleDefault(path) {
  log('__loadModuleDefault("' + path + '")');
  return { default: __helloComponent, __esModule: true };
}

function __loadPage(mod, name, config, pageId, VueGetter, options) {
  log('__loadPage name=' + describe(name) + ' pageId=' + describe(pageId));
  log('  config=' + describe(config, 1));
  log('  VueGetter=' + describe(VueGetter));
  log('  options=' + describe(options, 1));
  log('  mod=' + describe(mod));
  return null;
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
