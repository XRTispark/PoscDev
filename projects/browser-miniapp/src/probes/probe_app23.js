// 探针 v23：用 Proxy 记录框架对模块对象的每一次属性访问，精确定位期望结构
function log(m) { try { console.warn('[BRM] ' + m); } catch (e) {} }
log('v23 start');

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

// 记录框架访问的每个属性
function watch(target, label) {
  var accesses = [];
  return new Proxy(target, {
    get: function (t, prop) {
      var v;
      try { v = t[prop]; } catch (e) { v = undefined; }
      var t2 = (v === null) ? 'null' : typeof v;
      if (typeof prop === 'string') {
        accesses.push(prop + ':' + t2);
        if (accesses.length <= 40) log(label + ' get ' + prop + ' -> ' + t2);
      }
      return v;
    },
    has: function (t, prop) {
      if (typeof prop === 'string') log(label + ' has ' + prop);
      return prop in t;
    }
  });
}

function __loadModuleDefault(path) {
  log('__loadModuleDefault("' + path + '")');
  var m = { default: __helloComponent, __esModule: true };
  return watch(m, 'MOD');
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
export { __AppClazz, __loadModuleDefault, __helloComponent, BasePage };
