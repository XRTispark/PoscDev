// 探针 v18：__loadPage 返回真正的 Page 实例（用 config.Vue 创建根组件）
function log(m) { try { console.warn('[BRH] ' + m); } catch (e) {} }
log('v18 start');

function BasePage() {}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onShow = function () {
  log('BasePage.onShow; $root=' + (this.$root ? 'yes' : 'no'));
  if (this.$root && this.$root.onShow) this.$root.onShow();
};
BasePage.prototype.onHide = function () {};
BasePage.prototype.onUnload = function () {};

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
    log('render called');
    return h('div', {
      style: { width: '100%', height: '100%', backgroundColor: '#0d1b2a',
               display: 'flex', alignItems: 'center', justifyContent: 'center' }
    }, [h('text', { style: { fontSize: '28px', color: '#e0e1dd' } }, this.msg)]);
  }
};

function __loadModuleDefault(path) {
  log('__loadModuleDefault("' + path + '")');
  return { default: __helloComponent, __esModule: true };
}

function __loadPage(mod, name, cfg, pageId, getVue, options) {
  log('__loadPage name=' + name + ' pageId=' + pageId);

  var page = new BasePage();
  page.$pageName = name;
  page.$pageId = pageId;

  // 用框架给的 Vue 构造器 + 组件选项创建根实例
  try {
    var Vue = (typeof getVue === 'function') ? getVue() : (cfg && cfg.Vue && cfg.Vue());
    log('Vue obtained: ' + typeof Vue);
    if (Vue) {
      var comp = mod && (mod.default || mod);
      log('comp=' + (comp ? comp.name : 'null'));
      var root = new Vue({
        name: 'PageRoot',
        render: function (h) {
          return h(comp);
        }
      });
      page.$root = root;
      log('page.$root set');
    }
  } catch (e) {
    log('create root err: ' + e);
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
