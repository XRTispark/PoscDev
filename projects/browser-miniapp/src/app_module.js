// ============================================================================
// browser-miniapp — 浏览器小程序
//
// 实测确认的 falcon 约定（S6P / QuickJS 2020-07-05）：
//   1. 必须挂 $falcon.__AppClazz（框架据此 new 实例并跑生命周期）
//   2. $falcon.App 是 ES class，不能 .call()；用普通 function + Object.create 原型链
//   3. 构造函数里不要碰 $data/$mvvmEnv 等保留字段（会触发框架内部 setter 报错）
//   4. onLaunch 在本环境下会被框架的 launchOptions 合并挡住
//      -> 所有初始化统一放在 onShow（已实测可执行）
//   5. 页面映射用 __pages 全局对象
//   6. 网络能力：$falcon.jsapi['http.request']（设备没有 curl，只有 busybox wget）
// ============================================================================

function log(m) {
  try { if (typeof console !== 'undefined' && console.warn) console.warn('[browser] ' + m); } catch (e) {}
}

// ---- BasePage ------------------------------------------------------------------
function BasePage() {}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;

BasePage.prototype.onLoad = function (options) {
  this.options = options;
  log('BasePage.onLoad');
};

BasePage.prototype.onShow = function () {
  if (this.$root && this.$root.onShow) this.$root.onShow();
};

BasePage.prototype.onHide = function () {
  if (this.$root && this.$root.onHide) this.$root.onHide();
};

BasePage.prototype.onUnload = function () {
  if (this.$root && this.$root.onUnload) this.$root.onUnload();
};

BasePage.prototype.beforeVueInstantiate = function (Vue) {
  try {
    Vue.prototype.$workspace = (typeof globalThis !== 'undefined') ? globalThis.$workspace : undefined;
    Vue.prototype.$appid = (typeof globalThis !== 'undefined') ? globalThis.$appid : undefined;
  } catch (e) {}
};

// ---- App -----------------------------------------------------------------------
function App() {
  log('App ctor');
}
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;

App.prototype.onLaunch = function (options) {
  log('onLaunch');
  this.__boot();
};

App.prototype.onShow = function () {
  log('onShow');
  this.__boot();
};

App.prototype.onHide = function () { log('onHide'); };
App.prototype.onDestroy = function () { log('onDestroy'); };

App.prototype.__boot = function () {
  if (this.__booted) return;
  this.__booted = true;

  var sw = ($falcon.env && $falcon.env.screenWidth) || 960;
  var sh = ($falcon.env && $falcon.env.screenHeight) || 266;

  try { this.setViewPort(sw); log('viewPort=' + sw + 'x' + sh); } catch (e) { log('setViewPort err ' + e); }
  try { $falcon.useDefaultBasePageClass(BasePage); log('BasePage ok'); } catch (e) { log('basePage err ' + e); }

  // 探测网络 API
  try {
    var api = $falcon.jsapi || {};
    var names = Object.getOwnPropertyNames(api);
    log('jsapi(' + names.length + '): ' + names.join(','));
  } catch (e) { log('jsapi probe err ' + e); }
};

// ---- 注册 ----------------------------------------------------------------------
$falcon.__AppClazz = App;
if (typeof globalThis !== 'undefined') globalThis.__AppClazz = App;
if (typeof globalThis !== 'undefined') globalThis.__pages = {};

log('registered');

export default App;
export { App, BasePage };
