// 探针：确认 falcon 框架对 app.js 模块的加载约定
// 必须编译为 ES MODULE（qjsc_cvi MODULE 模式），模块名 app.js

function log(msg) {
  try {
    if (typeof console !== 'undefined' && console.warn) console.warn('[BROWSER] ' + msg);
  } catch (e) {}
}

log('probe module evaluated');

// 把运行时可见的东西全打出来
try {
  log('typeof $falcon = ' + typeof $falcon);
  if (typeof $falcon !== 'undefined') {
    var keys = [];
    for (var k in $falcon) keys.push(k);
    log('$falcon keys(' + keys.length + ') = ' + keys.join(','));
    log('$falcon.App = ' + typeof $falcon.App + '  Page = ' + typeof $falcon.Page);
  }
} catch (e) {
  log('probe $falcon error: ' + e);
}

try {
  log('typeof bridge = ' + typeof bridge);
  log('typeof require = ' + typeof require);
  log('typeof globalThis = ' + typeof globalThis);
} catch (e) {
  log('probe globals error: ' + e);
}

function App() {
  log('App constructor called');
  try {
    $falcon.App.call(this);
  } catch (e) {
    log('App super call failed: ' + e);
  }
}

try {
  App.prototype = Object.create($falcon.App.prototype);
  App.prototype.constructor = App;
  log('App prototype wired');
} catch (e) {
  log('prototype wiring failed: ' + e);
}

App.prototype.onLaunch = function (options) {
  log('onLaunch CALLED, options=' + (options ? JSON.stringify(options) : 'null'));
  try {
    $falcon.App.prototype.onLaunch.call(this, options);
  } catch (e) {
    log('super onLaunch failed: ' + e);
  }
  try {
    this.setViewPort(960);
    log('setViewPort ok');
  } catch (e) {
    log('setViewPort failed: ' + e);
  }
};

App.prototype.onShow = function () { log('onShow'); };
App.prototype.onHide = function () { log('onHide'); };
App.prototype.onDestroy = function () { log('onDestroy'); };

log('App defined, typeof=' + typeof App);

export default App;
