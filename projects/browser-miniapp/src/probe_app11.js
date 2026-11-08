// App：基于已被验证的 BR3 形态（普通 function + prototype 链），补齐 mvvm 字段
function log(m) { try { console.warn('[browser] ' + m); } catch (e) {} }

function App() {
  // BR3 证明：不调用 $falcon.App.call，框架也能跑通
  this.$data = {};
  this.$mvvmEnv = {};
  this.$pageMap = {};
  this.$nextTick = function (fn) { try { setTimeout(fn, 0); } catch (e) {} };
  this.$meta = { appid: '8001793132491307' };
  log('App ctor');
}
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;

App.prototype.onLaunch = function (o) {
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
  log('boot: env ' + sw + 'x' + sh);
  try { this.setViewPort(sw); log('setViewPort ok'); } catch (e) { log('svp ' + e); }
  try { $falcon.useDefaultBasePageClass(BasePage); log('BasePage registered'); } catch (e) { log('reg ' + e); }
  try {
    var keys = Object.getOwnPropertyNames($falcon.jsapi);
    log('jsapi(' + keys.length + '): ' + keys.slice(0, 16).join(','));
  } catch (e) { log('jsapi err ' + e); }
};

function BasePage() {
  this.$data = {};
}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onLoad = function () {};
BasePage.prototype.onShow = function () {};
BasePage.prototype.onHide = function () {};
BasePage.prototype.onUnload = function () {};

$falcon.__AppClazz = App;
if (typeof globalThis !== 'undefined') globalThis.__AppClazz = App;
log('registered');

export default App;
export { App, BasePage };
