// 探针 App — 按设备 falcon 加载约定导出
// 设备侧约定：isSingleJsBundle + __AppClazz + __loadModuleDefault

function App() {
  $falcon.App.call(this);
}
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;

App.prototype.onLaunch = function (options) {
  try {
    $falcon.App.prototype.onLaunch.call(this, options);
  } catch (e) {
    console.warn('[PROBE] super.onLaunch err: ' + e);
  }

  var designWidth = 960;
  try {
    if ($falcon.env && $falcon.env.screenWidth) {
      designWidth = $falcon.env.screenWidth;
    }
    this.setViewPort(designWidth);
  } catch (e2) {
    console.warn('[PROBE] setViewPort err: ' + e2);
  }

  try {
    $falcon.useDefaultBasePageClass(BasePage);
  } catch (e3) {
    console.warn('[PROBE] useDefaultBasePageClass err: ' + e3);
  }

  this.__pages = {
    'pages/index/index.vue': 'index'
  };

  console.warn('[PROBE] onLaunch done, env=' + JSON.stringify($falcon.env || {}));
};

App.prototype.onShow = function () {
  try { $falcon.App.prototype.onShow.call(this); } catch (e) {}
};
App.prototype.onHide = function () {
  try { $falcon.App.prototype.onHide.call(this); } catch (e) {}
};
App.prototype.onDestroy = function () {
  try { $falcon.App.prototype.onDestroy.call(this); } catch (e) {}
};

// ---- 设备加载约定 ----
var __AppClazz = App;

var __moduleRegistry = {
  'pages/index/index.vue': __indexComponent
};

function __loadModuleDefault(name) {
  try {
    console.warn('[PROBE] loadModule: ' + name);
  } catch (e) {}
  if (__moduleRegistry[name]) {
    return __moduleRegistry[name];
  }
  // 兼容带哈希/带扩展名的写法
  var base = String(name || '').split('/').pop();
  for (var k in __moduleRegistry) {
    if (k.split('/').pop() === base) {
      return __moduleRegistry[k];
    }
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

console.warn('[PROBE] app.js loaded, __AppClazz=' + (typeof __AppClazz));
