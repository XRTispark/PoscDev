// 探针 v27：结合两条已验证的事实
//   A) __loadModuleDefault 返回 Page 类 -> 框架 new 它并调 onLoad/onShow  ✔ 已实测
//   B) __loadPage 的 arg4 就是 Vue 构造器                        ✔ 已实测
// 现在自己实现 __loadPage：手工 new Vue 根实例并渲染组件
function log(m) { try { console.warn('[BRQ] ' + m); } catch (e) {} }
log('v27 start');

function BasePage(opts) { this.__opts = opts || {}; }
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onLoad = function () {};
BasePage.prototype.onShow = function () {};
BasePage.prototype.onHide = function () {};
BasePage.prototype.onUnload = function () {};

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

// __loadPage(mod, name, cfg, pageId, Vue, options)
function __loadPage(mod, name, cfg, pageId, Vue, options) {
  log('__loadPage name=' + name + ' pageId=' + pageId + ' Vue=' + typeof Vue);

  var page = new BasePage(options);
  page.$pageName = name;
  page.$pageId = pageId;

  var comp = (mod && (mod.default || mod)) || __helloComponent;
  log('comp.name=' + (comp && comp.name));

  if (typeof Vue === 'function') {
    try {
      // 框架的 Page 基类可能需要 $root 承载渲染
      var root = new Vue({
        name: 'PageRoot',
        render: function (h) { return h(comp); }
      });
      page.$root = root;
      log('$root created ok');
    } catch (e) {
      log('new Vue err: ' + e);
    }
  } else {
    log('Vue 不是函数: ' + typeof Vue);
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
