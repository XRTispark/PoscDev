// 探针 v25：Page 类已被框架正确实例化（onLoad/onShow 已触发）
// 现在补上 Vue 根实例，让界面渲染出来
function log(m) { try { console.warn('[BRO] ' + m); } catch (e) {} }
log('v25 start');

function BasePage() { log('BasePage ctor'); }
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;

BasePage.prototype.onLoad = function (o) {
  log('BasePage.onLoad');
  this.options = o;
  // 框架在 onLoad 之后会用 $root 去 load/show，所以这里尝试自建 Vue 根
  this.__ensureRoot();
};

BasePage.prototype.onShow = function () {
  log('BasePage.onShow; $root=' + (this.$root ? 'yes' : 'no'));
  this.__ensureRoot();
  if (this.$root && this.$root.onShow) {
    try { this.$root.onShow(); } catch (e) { log('root.onShow err ' + e); }
  }
};

BasePage.prototype.onHide = function () {};
BasePage.prototype.onUnload = function () { log('BasePage.onUnload'); };

BasePage.prototype.beforeVueInstantiate = function (Vue) {
  log('*** beforeVueInstantiate, typeof Vue=' + typeof Vue);
  this.__Vue = Vue;
};

BasePage.prototype.__ensureRoot = function () {
  if (this.$root) { log('$root already'); return; }
  log('__ensureRoot: Vue=' + typeof this.__Vue + ' comp=' + typeof this.component);
  var Vue = this.__Vue;
  var comp = this.component;
  if (!Vue || !comp) { log('missing Vue or component'); return; }
  try {
    this.$root = new Vue({
      name: 'PageRoot',
      render: function (h) { return h(comp); }
    });
    log('$root created');
  } catch (e) {
    log('create $root err: ' + e);
  }
};

function App() { log('App ctor'); }
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;
App.prototype.onLaunch = function () {
  log('onLaunch');
  try { this.setViewPort(960); } catch (e) {}
  try { $falcon.useDefaultBasePageClass(BasePage); log('BasePage ok'); } catch (e) { log('reg ' + e); }
};
App.prototype.onShow = function () { log('onShow'); };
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
    }, [
      h('text', { style: { fontSize: '28px', color: '#e0e1dd' } }, this.msg)
    ]);
  }
};

function IndexPageClass() {}
IndexPageClass.prototype = Object.create(BasePage.prototype);
IndexPageClass.prototype.constructor = IndexPageClass;
IndexPageClass.prototype.component = __helloComponent;
IndexPageClass.prototype.$component = __helloComponent;

function __loadModuleDefault(path) {
  log('__loadModuleDefault("' + path + '") -> Page class');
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
