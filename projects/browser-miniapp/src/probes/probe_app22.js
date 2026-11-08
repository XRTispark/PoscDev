// 探针 v22：不覆盖 __loadPage（loli 真实包没有它），只提供 __pages + __loadModuleDefault
function log(m) { try { console.warn('[BRL] ' + m); } catch (e) {} }
log('v22 start');

function BasePage() { log('BasePage ctor'); }
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onLoad = function (o) { log('BasePage.onLoad'); this.options = o; };
BasePage.prototype.onShow = function () {
  log('BasePage.onShow; $root=' + (this.$root ? 'yes' : 'no'));
  if (this.$root && this.$root.onShow) this.$root.onShow();
};
BasePage.prototype.onHide = function () {};
BasePage.prototype.onUnload = function () { log('BasePage.onUnload'); };
BasePage.prototype.beforeVueInstantiate = function (Vue) {
  log('*** beforeVueInstantiate, typeof Vue=' + typeof Vue);
};

function App() { log('App ctor'); }
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;
App.prototype.onLaunch = function () {
  log('onLaunch');
  try { this.setViewPort(960); log('svp ok'); } catch (e) { log('svp ' + e); }
  try { $falcon.useDefaultBasePageClass(BasePage); log('BasePage ok'); } catch (e) { log('reg ' + e); }
};
App.prototype.onShow = function () { log('onShow'); };
App.prototype.onHide = function () { log('onHide'); };
App.prototype.onDestroy = function () { log('onDestroy'); };

var __helloComponent = {
  name: 'index',
  data: function () { return { msg: '浏览器' }; },
  render: function () {
    var h = this.$createElement || this._c;
    if (!h) { log('render: no h'); return null; }
    log('*** render CALLED ***');
    return h('div', {
      style: { width: '100%', height: '100%', backgroundColor: '#0d1b2a' }
    }, [h('text', { style: { fontSize: '28px', color: '#e0e1dd' } }, this.msg)]);
  }
};

function __loadModuleDefault(path) {
  log('__loadModuleDefault("' + path + '")');
  return { default: __helloComponent, __esModule: true };
}

var __AppClazz = App;

// __pages 映射：页面路径 -> 模块名
var __pages = {
  'pages/index/index': 'index',
  'pages/index/index.vue': 'index'
};

try {
  $falcon.__AppClazz = __AppClazz;
  $falcon.__loadModuleDefault = __loadModuleDefault;
  $falcon.__pages = __pages;
} catch (e) {}
try {
  if (typeof globalThis !== 'undefined') {
    globalThis.__AppClazz = __AppClazz;
    globalThis.__loadModuleDefault = __loadModuleDefault;
    globalThis.__pages = __pages;
    globalThis.isSingleJsBundle = true;
  }
  log('pages registered (no __loadPage override)');
} catch (e) {}

log('registered');
export default __AppClazz;
export { __AppClazz, __loadModuleDefault, __pages, __helloComponent, BasePage };
