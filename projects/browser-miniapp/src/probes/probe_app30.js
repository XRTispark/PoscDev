// 探针 v30：验证框架会自己调 setRootComponent —— 关键是 Page 要暴露正确的 $root 结构
function log(m) { try { console.warn('[BRT] ' + m); } catch (e) {} }
log('v30 start');

function BasePage() {}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onLoad = function (o) { log('Page.onLoad'); };
BasePage.prototype.onShow = function () { log('Page.onShow'); };
BasePage.prototype.onHide = function () { log('Page.onHide'); };
BasePage.prototype.onUnload = function () {};

function App() {
  log('App ctor');
  // $meta 只声明生命周期名，让框架按 onLaunch/onShow 回调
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
  // 返回完整模块对象
  var mod = { default: __helloComponent, __esModule: true };
  mod.component = __helloComponent;
  mod.name = 'index';
  return mod;
}

function __loadPage(mod, name, cfg, pageId, Vue, options) {
  log('__loadPage name=' + name);
  // 不自己造 Vue，直接给框架一个带 component 的 page
  var page = new BasePage();
  page.$pageName = name;
  page.$pageId = pageId;
  page.component = (mod && (mod.default || mod.component || mod)) || __helloComponent;
  log('page.component.name=' + (page.component && page.component.name));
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
