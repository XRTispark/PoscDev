// 探针 v24：框架读 mod.then + mod.prototype => 它期待 Promise-like 或函数（类）
// 这里直接把页面组件当作"模块类"返回，同时保留 then=undefined 的普通对象形态对比
function log(m) { try { console.warn('[BRN] ' + m); } catch (e) {} }
log('v24 start');

function BasePage() { log('BasePage ctor'); }
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onLoad = function (o) { log('BasePage.onLoad'); };
BasePage.prototype.onShow = function () { log('BasePage.onShow'); };
BasePage.prototype.onHide = function () {};
BasePage.prototype.onUnload = function () {};
BasePage.prototype.beforeVueInstantiate = function (Vue) { log('*** beforeVueInstantiate'); };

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
    if (!h) { log('render: no h'); return null; }
    log('*** render CALLED ***');
    return h('div', {
      style: { width: '100%', height: '100%', backgroundColor: '#123456' }
    }, [h('text', { style: { fontSize: '28px', color: '#fff' } }, this.msg)]);
  }
};

// 关键实验：返回一个"看起来像 Page 类"的对象
// 框架读了 .then（判 Promise）和 .prototype（判 类/构造器）
function IndexPageClass() {}
IndexPageClass.prototype = Object.create(BasePage.prototype);
IndexPageClass.prototype.constructor = IndexPageClass;
IndexPageClass.prototype.component = __helloComponent;

function __loadModuleDefault(path) {
  log('__loadModuleDefault("' + path + '") -> returning Page CLASS');
  return IndexPageClass;
}

var __AppClazz = App;
try {
  $falcon.__AppClazz = __AppClazz;
  $falcon.__loadModuleDefault = __loadModuleDefault;
} catch (e) {}
try {
  if (typeof globalThis !== 'undefined') {
    globalThis.__AppClazz = __AppClazz;
    globalThis.__loadModuleDefault = __loadModuleDefault;
    globalThis.__pages = { 'pages/index/index': 'index' };
    globalThis.isSingleJsBundle = true;
  }
} catch (e) {}

log('registered');
export default __AppClazz;
export { __AppClazz, __loadModuleDefault, __helloComponent, BasePage, IndexPageClass };
