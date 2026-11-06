// app.js — 最小可用版：先确保 App 能被实例化并跑 onLaunch

var isSingleJsBundle = true;

function App() {
  console.warn('[PROBE] App ctor invoked');
  try {
    $falcon.App.call(this);
    console.warn('[PROBE] super ctor ok');
  } catch (e) {
    console.warn('[PROBE] super ctor err: ' + e);
  }
  this.__pages = { 'pages/index/index.vue': 'index' };
}
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;

App.prototype.onLaunch = function (options) {
  console.warn('[PROBE] >>> onLaunch CALLED');
  try {
    $falcon.App.prototype.onLaunch.call(this, options);
    console.warn('[PROBE] super onLaunch ok');
  } catch (e) {
    console.warn('[PROBE] super onLaunch err: ' + e);
  }
  try {
    var w = 960;
    if ($falcon.env && $falcon.env.screenWidth) { w = $falcon.env.screenWidth; }
    this.setViewPort(w);
    console.warn('[PROBE] setViewPort ok w=' + w);
  } catch (e2) {
    console.warn('[PROBE] setViewPort err: ' + e2);
  }
  try {
    $falcon.useDefaultBasePageClass(BasePage);
    console.warn('[PROBE] useDefaultBasePageClass ok');
  } catch (e3) {
    console.warn('[PROBE] useDefaultBasePageClass err: ' + e3);
  }
  try {
    console.warn('[PROBE] env=' + JSON.stringify($falcon.env || {}));
  } catch (e4) {}
};

App.prototype.onShow = function () {
  console.warn('[PROBE] >>> onShow');
  try { $falcon.App.prototype.onShow.call(this); } catch (e) {}
};
App.prototype.onHide = function () {
  console.warn('[PROBE] >>> onHide');
  try { $falcon.App.prototype.onHide.call(this); } catch (e) {}
};
App.prototype.onDestroy = function () {
  console.warn('[PROBE] >>> onDestroy');
  try { $falcon.App.prototype.onDestroy.call(this); } catch (e) {}
};

// 导出给框架
var __AppClazz = App;

function __loadModuleDefault(name) {
  console.warn('[PROBE] __loadModuleDefault(' + name + ')');
  if (typeof __indexComponent !== 'undefined') {
    return __indexComponent;
  }
  return null;
}

try {
  globalThis['window'] = {
    requestAnimationFrame: function (cb) { return setTimeout(cb, 16); },
    cancelAnimationFrame: function (id) { clearTimeout(id); }
  };
} catch (e) {}

try {
  globalThis['process'] = { env: { NODE_ENV: 'production' } };
} catch (e) {}

console.warn('[PROBE] app.js loaded ok, App=' + (typeof __AppClazz));
