// 探针 v16：打印 __loadPage 的实际调用参数（含类型与完整值）
function log(m) { try { console.warn('[BRF] ' + m); } catch (e) {} }
log('v16 start');

function desc(v) {
  if (v === null) return 'null';
  if (v === undefined) return 'undefined';
  var t = typeof v;
  if (t === 'string') return 'string("' + v.substring(0, 60) + '")';
  if (t === 'function') return 'function(' + (v.name || '?') + ')';
  if (t === 'object') {
    var ks = [];
    try { for (var k in v) ks.push(k); } catch (e) {}
    return 'object{' + ks.slice(0, 12).join(',') + '}';
  }
  return t + '(' + String(v) + ')';
}

function BasePage() {}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onShow = function () {};
BasePage.prototype.onLoad = function () {};

function App() { log('App ctor'); }
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;
App.prototype.onLaunch = function () {
  log('onLaunch');
};
App.prototype.onShow = function () { log('onShow'); };
App.prototype.onHide = function () { log('onHide'); };
App.prototype.onDestroy = function () { log('onDestroy'); };

var __helloComponent = {
  name: 'index',
  data: function () { return { msg: 'hello' }; },
  render: function () {
    var h = this.$createElement || this._c;
    if (!h) return null;
    return h('div', {
      style: { width: '100%', height: '100%', backgroundColor: '#123456',
               display: 'flex', alignItems: 'center', justifyContent: 'center' }
    }, [h('text', { style: { fontSize: '26px', color: '#ffffff' } }, this.msg)]);
  }
};

function __loadModuleDefault(path) {
  log('__loadModuleDefault(' + desc(path) + ')');
  return { default: __helloComponent, __esModule: true };
}

function __loadPage() {
  var parts = [];
  for (var i = 0; i < arguments.length; i++) {
    parts.push('arg' + i + '=' + desc(arguments[i]));
  }
  log('__loadPage(' + parts.join(', ') + ')');
  // 返回一个 Page 实例试试
  return null;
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
