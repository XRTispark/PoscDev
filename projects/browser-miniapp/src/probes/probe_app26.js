// 探针 v26：Page 类在构造时保存 getVue（实测就是 Vue 构造器本身）
function log(m) { try { console.warn('[BRP] ' + m); } catch (e) {} }
log('v26 start');

// 框架把 Vue 构造器作为第 5 个参数传给 __loadPage；
// 但走 __loadModuleDefault 路径时，Page 类构造函数会收到 options。
// 这里把 Vue 从全局抓取（v19 实测 getVue 就是 Vue）
var __VUE = null;

function BasePage(opts) {
  log('BasePage ctor');
  if (opts) {
    for (var k in opts) {
      if (Object.prototype.hasOwnProperty.call(opts, k)) this[k] = opts[k];
    }
  }
}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;

BasePage.prototype.onLoad = function (o) {
  log('BasePage.onLoad');
  this.options = o;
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
BasePage.prototype.onUnload = function () {};
BasePage.prototype.beforeVueInstantiate = function (Vue) {
  log('*** beforeVueInstantiate, typeof Vue=' + typeof Vue);
  __VUE = Vue;
};

BasePage.prototype.__ensureRoot = function () {
  if (this.$root) { log('$root exists'); return; }

  var Vue = __VUE || this.$Vue;
  var comp = this.component;
  log('ensureRoot: Vue=' + typeof Vue + ' comp=' + typeof comp);

  if (!Vue) { log('Vue 仍然缺失'); return; }
  if (!comp) { log('component 缺失'); return; }

  try {
    this.$root = new Vue({
      name: 'PageRoot',
      render: function (h) { return h(comp); }
    });
    log('$root created, $el=' + (this.$root.$el ? 'yes' : 'no'));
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
    }, [h('text', { style: { fontSize: '28px', color: '#e0e1dd' } }, this.msg)]);
  }
};

function IndexPageClass(opts) { BasePage.call(this, opts); }
IndexPageClass.prototype = Object.create(BasePage.prototype);
IndexPageClass.prototype.constructor = IndexPageClass;
IndexPageClass.prototype.component = __helloComponent;
IndexPageClass.prototype.$component = __helloComponent;

function __loadModuleDefault(path) {
  log('__loadModuleDefault("' + path + '")');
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
