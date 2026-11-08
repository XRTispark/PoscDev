// 探针 v33：$mvvmEnv 挂在 App 实例 + $falcon 上（报错处可能是别的对象）
function log(m) { try { console.warn('[BRW] ' + m); } catch (e) {} }
log('v33 start');

function BasePage() {}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onLoad = function (o) { log('Page.onLoad'); };
BasePage.prototype.onShow = function () { log('Page.onShow'); };
BasePage.prototype.onHide = function () {};
BasePage.prototype.onUnload = function () {};
BasePage.prototype.setRootComponent = function (c) { this.$root = c; };

function App() {
  log('App ctor');
  this.$meta = { launch: 'onLaunch', show: 'onShow', hide: 'onHide', destroy: 'onDestroy' };
  this.$mvvmEnv = { appId: '8001793132491307', debug: false, document: {}, frameworkVersion: '1.3.0' };
  this.$nextTick = function (fn) { try { setTimeout(fn, 0); } catch (e) {} };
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
      style: { width: '100%', height: '100%', backgroundColor: '#0d1b2a' }
    }, [h('text', { style: { fontSize: '28px', color: '#e0e1dd' } }, this.msg)]);
  }
};

function __loadModuleDefault(path) {
  log('__loadModuleDefault("' + path + '")');
  return { default: __helloComponent, __esModule: true, component: __helloComponent };
}

function __loadPage(mod, name, cfg, pageId, Vue, options) {
  log('__loadPage name=' + name);
  var page = new BasePage();
  page.$pageName = name;
  page.$pageId = pageId;

  var comp = (mod && (mod.default || mod.component || mod)) || __helloComponent;

  if (typeof Vue === 'function') {
    var env = {
      appId: '8001793132491307',
      appPath: ($falcon.$_appInfo && $falcon.$_appInfo.appPath) || '',
      pageId: pageId,
      pageName: name,
      debug: false,
      document: {},
      frameworkVersion: '1.3.0',
      env: (cfg && cfg.config && cfg.config.env) || {}
    };

    // 多点注入，覆盖框架可能取用 $mvvmEnv 的所有位置
    try { $falcon.$mvvmEnv = $falcon.$mvvmEnv || env; } catch (e) {}
    try { if ($falcon.$app && !$falcon.$app.$mvvmEnv) $falcon.$app.$mvvmEnv = env; } catch (e) {}
    try { if (!Vue.prototype.$mvvmEnv) Vue.prototype.$mvvmEnv = env; } catch (e) {}
    try { page.$mvvmEnv = env; } catch (e) {}

    try {
      var vm = new Vue({
        name: 'PageRoot',
        $mvvmEnv: env,
        render: function (h) { return h(comp); }
      });
      vm.$mvvmEnv = env;
      log('vm created, $mvvmEnv=' + (vm.$mvvmEnv ? 'yes' : 'no'));

      try {
        vm.$mount();
        log('$mount ok');
      } catch (e) {
        log('$mount err: ' + e);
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
