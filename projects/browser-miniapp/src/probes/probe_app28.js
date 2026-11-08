// 探针 v28：框架在 _performAppLifeCycle 里走 trigger(type) -> app.$meta[type]
// 所以 App 实例必须有 $meta = { launch, show, hide, destroy, error... }
function log(m) { try { console.warn('[BRR] ' + m); } catch (e) {} }
log('v28 start');

function BasePage(opts) { this.__opts = opts || {}; }
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onLoad = function () {};
BasePage.prototype.onShow = function () {};
BasePage.prototype.onHide = function () {};
BasePage.prototype.onUnload = function () {};

function App() {
  log('App ctor');
  var self = this;
  // 关键：$meta 是生命周期方法表
  this.$meta = {
    launch: function (o) { log('$meta.launch'); self.onLaunch(o); },
    show: function () { log('$meta.show'); self.onShow(); },
    hide: function () { log('$meta.hide'); self.onHide(); },
    destroy: function () { log('$meta.destroy'); self.onDestroy(); },
    error: function (e) { log('$meta.error ' + e); }
  };
}
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;

App.prototype.onLaunch = function () {
  log('*** onLaunch ***');
  try { this.setViewPort(960); log('setViewPort ok'); } catch (e) { log('svp ' + e); }
  try { $falcon.useDefaultBasePageClass(BasePage); log('BasePage ok'); } catch (e) { log('reg ' + e); }
};
App.prototype.onShow = function () { log('*** onShow ***'); };
App.prototype.onHide = function () { log('onHide'); };
App.prototype.onDestroy = function () { log('onDestroy'); };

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
  var page = new BasePage(options);
  page.$pageName = name;
  page.$pageId = pageId;
  var comp = (mod && (mod.default || mod)) || __helloComponent;
  if (typeof Vue === 'function') {
    try {
      page.$root = new Vue({
        name: 'PageRoot',
        render: function (h) { return h(comp); }
      });
      log('$root created');
    } catch (e) { log('new Vue err ' + e); }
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
