// 探针 v20：__loadPage 只返回 new BasePage()，让框架自己创建 Vue 并设置 $root
function log(m) { try { console.warn('[BRJ] ' + m); } catch (e) {} }
log('v20 start');

function BasePage() { this.__tokens = []; }
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onLoad = function (o) { log('BasePage.onLoad'); this.options = o; };
BasePage.prototype.onShow = function () {
  log('BasePage.onShow; $root=' + (this.$root ? 'yes' : 'no'));
  if (this.$root && this.$root.onShow) this.$root.onShow();
};
BasePage.prototype.onHide = function () { log('BasePage.onHide'); };
BasePage.prototype.onUnload = function () { log('BasePage.onUnload'); };
BasePage.prototype.beforeVueInstantiate = function (Vue) {
  log('*** beforeVueInstantiate, Vue=' + typeof Vue);
  try {
    Vue.prototype.$workspace = (typeof globalThis !== 'undefined') ? globalThis.$workspace : undefined;
    Vue.prototype.$appid = (typeof globalThis !== 'undefined') ? globalThis.$appid : undefined;
    log('Vue prototype patched');
  } catch (e) { log('patch err ' + e); }
};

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
  data: function () { return { msg: '浏览器' }; },
  render: function () {
    var h = this.$createElement || this._c;
    if (!h) { log('render no h'); return null; }
    log('*** render CALLED ***');
    return h('div', {
      style: { width: '100%', height: '100%', backgroundColor: '#0d1b2a',
               display: 'flex', alignItems: 'center', justifyContent: 'center' }
    }, [h('text', { style: { fontSize: '28px', color: '#e0e1dd' } }, this.msg)]);
  }
};

function __loadModuleDefault(path) {
  log('__loadModuleDefault("' + path + '")');
  return { default: __helloComponent, __esModule: true };
}

function __loadPage(mod, name, cfg, pageId, getVue, options) {
  log('__loadPage name=' + name + ' pageId=' + pageId);
  var page = new BasePage();
  page.$pageName = name;
  page.$pageId = pageId;
  page.__mod = mod;
  page.__vueGetter = getVue;
  page.__pageConfig = cfg;
  page.component = mod && (mod.default || mod);
  log('returning BasePage instance');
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
