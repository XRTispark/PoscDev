// =====================================================================
// App 入口（ES5，原型链继承）
// $falcon 与 bridge 由设备运行时注入，不模拟
// =====================================================================

try {
  if (typeof window === 'undefined') {
    var _g = (typeof globalThis !== 'undefined') ? globalThis : (typeof global !== 'undefined') ? global : {};
    _g.window = {
      requestAnimationFrame: function (cb) { return setTimeout(cb, 16); },
      cancelAnimationFrame: function (id) { clearTimeout(id); }
    };
  }
} catch (e) { }

try {
  if (typeof process === 'undefined') {
    var _g2 = (typeof globalThis !== 'undefined') ? globalThis : (typeof global !== 'undefined') ? global : {};
    _g2.process = { env: { NODE_ENV: 'production' } };
  }
} catch (e) { }

function App() {
  $falcon.App.call(this);
}
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;

App.prototype.onLaunch = function (options) {
  $falcon.App.prototype.onLaunch.call(this, options);

  var designWidth = 960;
  var screenWidth = 960;
  var screenHeight = 266;

  try {
    if ($falcon.env && $falcon.env.screenWidth) {
      screenWidth = $falcon.env.screenWidth;
      if ($falcon.env.screenHeight) {
        screenHeight = $falcon.env.screenHeight;
      }
      designWidth = screenWidth;
    }
  } catch (err) {
    if (typeof console !== 'undefined') {
      console.log('viewport detect failed: ' + err);
    }
  }

  try {
    this.setViewPort(designWidth);
  } catch (err) {
    if (typeof console !== 'undefined') {
      console.log('setViewPort failed: ' + err);
    }
  }

  this.screenInfo = {
    renderWidth: designWidth,
    renderHeight: screenHeight,
    screenWidth: screenWidth,
    screenHeight: screenHeight,
    designWidth: designWidth
  };

  $falcon.useDefaultBasePageClass(BasePage);

  this.__pages = {
    'pages/index/index.vue': 'index'
  };

  if (typeof console !== 'undefined') {
    console.log('CVI 移植工具已启动 ' + screenWidth + 'x' + screenHeight);
  }
};

App.prototype.onShow = function () {
  $falcon.App.prototype.onShow.call(this);
};

App.prototype.onHide = function () {
  $falcon.App.prototype.onHide.call(this);
};

App.prototype.onDestroy = function () {
  $falcon.App.prototype.onDestroy.call(this);
};
