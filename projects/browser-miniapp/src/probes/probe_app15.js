// 探针 v15：__loadModuleDefault 返回真实页面组件，看能否渲染
function log(m) { try { console.warn('[BRE] ' + m); } catch (e) {} }
log('v15 start');

function BasePage() {}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onLoad = function () {};
BasePage.prototype.onShow = function () { log('BasePage.onShow'); };
BasePage.prototype.onUnload = function () {};

function App() { log('App ctor'); }
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;
App.prototype.onLaunch = function (o) {
  log('onLaunch');
  try { this.setViewPort(960); } catch (e) {}
  try { $falcon.useDefaultBasePageClass(BasePage); } catch (e) {}
};
App.prototype.onShow = function () { log('onShow'); };
App.prototype.onHide = function () { log('onHide'); };
App.prototype.onDestroy = function () { log('onDestroy'); };

// ---- 页面组件 --------------------------------------------------------------
// 用最简单可靠的形态：data + render（render 用 h）
var __helloComponent = {
  name: 'index',
  data: function () {
    return { msg: '浏览器已启动', tip: '这里是页面内容区域' };
  },
  render: function () {
    log('render CALLED');
    var h = this.$createElement || this._c;
    if (!h) { log('no $createElement/_c!'); return null; }
    return h('div', {
      style: {
        width: '100%', height: '100%',
        backgroundColor: '#0d1b2a',
        display: 'flex', flexDirection: 'column',
        alignItems: 'center', justifyContent: 'center'
      }
    }, [
      h('text', { style: { fontSize: '24px', color: '#e0e1dd' } }, this.msg),
      h('text', { style: { fontSize: '14px', color: '#778da3', marginTop: '12px' } }, this.tip)
    ]);
  }
};

function __loadModuleDefault(path) {
  log('__loadModuleDefault("' + path + '")');
  return { default: __helloComponent };
}

function __loadPage(name) {
  log('__loadPage("' + name + '")');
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
