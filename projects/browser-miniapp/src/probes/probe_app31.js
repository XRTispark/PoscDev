// 探针 v31：拿到 Vue 后直接 new 一个渲染实例，交给框架的渲染管线
function log(m) { try { console.warn('[BRU] ' + m); } catch (e) {} }
log('v31 start');

function BasePage() { this.__tokens = []; }
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onLoad = function (o) { log('Page.onLoad'); };
BasePage.prototype.onShow = function () { log('Page.onShow'); };
BasePage.prototype.onHide = function () {};
BasePage.prototype.onUnload = function () {};
BasePage.prototype.setRootComponent = function (c) {
  log('setRootComponent typeof=' + typeof c);
  this.$root = c;
};

function App() {
  log('App ctor');
  this.$meta = { launch: 'onLaunch', show: 'onShow', hide: 'onHide', destroy: 'onDestroy' };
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
  return { default: __helloComponent, __esModule: true, component: __helloComponent };
}

function __loadPage(mod, name, cfg, pageId, Vue, options) {
  log('__loadPage name=' + name + ' Vue=' + typeof Vue);

  var page = new BasePage();
  page.$pageName = name;
  page.$pageId = pageId;

  var comp = (mod && (mod.default || mod.component || mod)) || __helloComponent;

  if (typeof Vue === 'function') {
    try {
      // 关键：new Vue 后必须 attach 到渲染树，框架通过 setRootComponent 接
      var vm = new Vue({ name: 'PageRoot', render: function (h) { return h(comp); } });
      log('vm created; has $mount=' + (typeof vm.$mount));
      if (typeof vm.$mount === 'function') {
        try { vm.$mount(); log('$mount() ok'); } catch (e) { log('$mount err ' + e); }
      }
      page.setRootComponent(vm);
      log('setRootComponent(vm) done');
    } catch (e) {
      log('vm err: ' + e);
    }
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
