// 探针 v29：$meta 应为「生命周期映射到页面方法」，让框架自己走 load -> setRootComponent -> show
function log(m) { try { console.warn('[BRS] ' + m); } catch (e) {} }
log('v29 start');

function BasePage() { this.__x = 1; }
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;

BasePage.prototype.onLoad = function (o) { log('Page.onLoad'); this.options = o; };
BasePage.prototype.onShow = function () { log('Page.onShow'); };
BasePage.prototype.onHide = function () {};
BasePage.prototype.onUnload = function () {};

// 框架调用的挂载入口
BasePage.prototype.setRootComponent = function (c) { log('setRootComponent(' + typeof c + ')'); this.$root = c; };
BasePage.prototype.setRootComponentOptions = function (o) { log('setRootComponentOptions'); };
BasePage.prototype.beforeVueInstantiate = function (Vue) { log('beforeVueInstantiate'); };

function App() {
  log('App ctor');
  // $meta 提供生命周期方法的映射名
  this.$meta = {
    onLaunch: 'onLaunch',
    onShow: 'onShow',
    onHide: 'onHide',
    onDestroy: 'onDestroy'
  };
}
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;
App.prototype.onLaunch = function () {
  log('*** onLaunch ***');
  try { this.setViewPort(960); log('svp ok'); } catch (e) { log('svp ' + e); }
  try { $falcon.useDefaultBasePageClass(BasePage); log('BasePage ok'); } catch (e) { log('reg ' + e); }
};
App.prototype.onShow = function () { log('*** onShow ***'); };
App.prototype.onHide = function () {};
App.prototype.onDestroy = function () {};

var __helloComponent = {
  name: 'index',
  data: function () { return { msg: '浏览器已启动' }; },
  render: function () {
    var h = this.$createElement || this._c;
    if (!h) { log('render: no h'); return null; }
    log('*** render CALLED ***');
    return h('div', {
      style: { width: '100%', height: '100%', backgroundColor: '#0d1b2a',
               display: 'flex', flexDirection: 'column',
               alignItems: 'center', justifyContent: 'center' }
    }, [h('text', { style: { fontSize: '28px', color: '#e0e1dd' } }, this.msg)]);
  }
};

function __loadModuleDefault(path) {
  log('__loadModuleDefault("' + path + '")');
  return { default: __helloComponent, __esModule: true };
}

function __loadPage(mod, name, cfg, pageId, Vue, options) {
  log('__loadPage name=' + name + ' Vue=' + typeof Vue);
  var page = new BasePage();
  page.$pageName = name;
  page.$pageId = pageId;

  var comp = (mod && (mod.default || mod)) || __helloComponent;
  if (typeof Vue === 'function') {
    try {
      // 用 Vue.extend 造一个页面类，交给 setRootComponent
      var RootCtor = Vue.extend({
        name: 'PageRoot',
        render: function (h) { return h(comp); }
      });
      page.setRootComponentOptions && page.setRootComponentOptions({ component: RootCtor });
      log('RootCtor built');
    } catch (e) { log('build root err ' + e); }
  }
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
