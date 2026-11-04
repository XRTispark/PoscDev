// App entry - ES5 version using prototype inheritance
// $falcon and bridge are provided by device runtime as globals

// Set up window/process globals if not already defined by runtime
try {
  if (typeof window === 'undefined') {
    var g = (typeof globalThis !== 'undefined') ? globalThis : (typeof global !== 'undefined') ? global : {};
    g.window = {
      requestAnimationFrame: function(cb) { return setTimeout(cb, 16); },
      cancelAnimationFrame: function(id) { clearTimeout(id); }
    };
  }
} catch (e) {}

try {
  if (typeof process === 'undefined') {
    var g2 = (typeof globalThis !== 'undefined') ? globalThis : (typeof global !== 'undefined') ? global : {};
    g2.process = { env: { NODE_ENV: 'production' } };
  }
} catch (e) {}

function App() {
  $falcon.App.call(this);
}
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;

App.prototype.onLaunch = function(options) {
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
};

App.prototype.onShow = function() {
  $falcon.App.prototype.onShow.call(this);
};

App.prototype.onHide = function() {
  $falcon.App.prototype.onHide.call(this);
};

App.prototype.onDestroy = function() {
  $falcon.App.prototype.onDestroy.call(this);
};
