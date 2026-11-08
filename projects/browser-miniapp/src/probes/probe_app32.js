// 探针 v32：mount 需要 $mvvmEnv —— 在 Vue 原型上注入
function log(m) { try { console.warn('[BRV] ' + m); } catch (e) {} }
log('v32 start');

function BasePage() {}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onLoad = function (o) { log('Page.onLoad'); };
BasePage.prototype.onShow = function () { log('Page.onShow'); };
BasePage.prototype.onHide = function () {};
BasePage.prototype.onUnload = function () {};
BasePage.prototype.setRootComponent = function (c) { log('setRootComponent'); this.$root = c; };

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
      // mount 需要 $mvvmEnv（框架读 vm.$mvvmEnv）
      var env = {
        appId: ($falcon.$_appInfo && $falcon.$_appInfo.appId) || '8001793132491307',
        appPath: ($falcon.$_appInfo && $falcon.$_appInfo.appPath) || '',
        pageId: pageId,
        pageName: name,
        debug: false,
        document: {},
        __NVUE_MVVM__: true,
        frameworkVersion: '1.3.0',
        env: (cfg && cfg.config && cfg.config.env) || {}
      };

      if (!Vue.prototype.$mvvmEnv) {
        Vue.prototype.$mvvmEnv = env;
        log('Vue.prototype.$mvvmEnv set');
      }

      var vm = new Vue({
        name: 'PageRoot',
        $mvvmEnv: env,
        render: function (h) { return h(comp); }
      });
      log('vm created');

      try {
        var mounted = vm.$mount();
        log('$mount ok, $el=' + (mounted && mounted.$el ? 'yes' : 'no'));
      } catch (e) {
        log('$mount err ' + e);
      }
      page.setRootComponent(vm);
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
