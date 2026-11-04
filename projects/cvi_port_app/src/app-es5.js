// App - ES5 兼容版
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
    console.log('viewport detect failed: ' + err);
  }
  try {
    this.setViewPort(designWidth);
  } catch (err) {
    console.log('setViewPort failed: ' + err);
  }
  this.screenInfo = {
    renderWidth: designWidth,
    renderHeight: screenHeight,
    screenWidth: screenWidth,
    screenHeight: screenHeight,
    designWidth: designWidth
  };
  console.log('port tool screen ' + screenWidth + 'x' + screenHeight);

  $falcon.useDefaultBasePageClass(BasePage);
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

try {
  globalThis['window'] = {
    requestAnimationFrame: requestAnimationFrame,
    cancelAnimationFrame: cancelAnimationFrame
  };
} catch (err) {
  console.log(err);
}

try {
  globalThis['process'] = {
    env: { NODE_ENV: 'production' }
  };
} catch (err) {
  console.log(err);
}

globalThis.__app = App;
