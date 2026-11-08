// 探针 v21：__loadPage 返回 Page 实例，并让框架有机会调 beforeVueInstantiate
// 同时打印 page 实例的完整可枚举项，看框架期望什么字段
function log(m) { try { console.warn('[BRK] ' + m); } catch (e) {} }
log('v21 start');

function BasePage() {
  log('BasePage ctor');
}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onLoad = function (o) { log('onLoad'); };
BasePage.prototype.onShow = function () { log('onShow, $root=' + (this.$root ? 'yes' : 'no')); };
BasePage.prototype.onHide = function () {};
BasePage.prototype.onUnload = function () {};
BasePage.prototype.beforeVueInstantiate = function (Vue) {
  log('*** beforeVueInstantiate CALLED ***');
  try {
    if (Vue && Vue.prototype) {
      Vue.prototype.$workspace = globalThis.$workspace;
      Vue.prototype.$appid = globalThis.$appid;
    }
  } catch (e) { log('bv err ' + e); }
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

function __loadPage(mod, name, cfg, pageId, getVue, options) {
  log('__loadPage: name=' + name + ' pageId=' + pageId);
  var page = new BasePage();

  // 关键：把组件挂到 page 上（可能叫 $component / component / options）
  var comp = (mod && (mod.default || mod)) || __helloComponent;
  page.$component = comp;
  page.component = comp;
  page.options = options || {};
  page.$options = options || {};
  page.$pageName = name;
  page.$pageId = pageId;
  page.$pageConfig = cfg;
  page.$vueGetter = getVue;
  page.$meta = { pageName: name };

  // 记录实例自有属性
  log('page keys: ' + Object.getOwnPropertyNames(page).join(','));
  return page;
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
