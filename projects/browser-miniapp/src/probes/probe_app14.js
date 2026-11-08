// 探针 v14：单 JS bundle 模式（loli 用的正是这个）
// 证据：loli app.js.bin 的 atom 连续出现 isSingleJsBundle / __AppClazz / __loadModuleDefault
function log(m) { try { console.warn('[BRD] ' + m); } catch (e) {} }
log('v14 start');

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
  log('*** onLaunch ***');
  try { this.setViewPort(960); log('viewPort ok'); } catch (e) { log('svp ' + e); }
  try { $falcon.useDefaultBasePageClass(BasePage); log('BasePage ok'); } catch (e) { log('reg ' + e); }
};
App.prototype.onShow = function () { log('onShow'); };
App.prototype.onHide = function () { log('onHide'); };
App.prototype.onDestroy = function () { log('onDestroy'); };

// ---- 单 JS bundle 约定 --------------------------------------------------------
// 页面组件集合：框架用 __loadModuleDefault(modulePath) 取页面
var __pageComponents = {
  'pages/index/index.vue': null
};

function __loadModuleDefault(path) {
  log('__loadModuleDefault("' + path + '")');
  var m = __pageComponents[path];
  if (m) return m;
  return null;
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
  log('assigned to $falcon');
} catch (e) { log('assign err ' + e); }

try {
  if (typeof globalThis !== 'undefined') {
    globalThis.__AppClazz = __AppClazz;
    globalThis.__loadModuleDefault = __loadModuleDefault;
    globalThis.__loadPage = __loadPage;
    globalThis.__pages = { 'pages/index/index': 'index' };
    globalThis.isSingleJsBundle = true;
    log('assigned to globalThis');
  }
} catch (e) { log('global err ' + e); }

log('registered');

export default __AppClazz;
export { __AppClazz, __loadModuleDefault, __loadPage, BasePage };
