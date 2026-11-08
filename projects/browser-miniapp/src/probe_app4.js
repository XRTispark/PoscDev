// 探针 v4：确认 App 生命周期 + 页面加载机制
function log(m) { try { console.warn('[BR4] ' + m); } catch (e) {} }

function callSuper(Base, self, args) {
  var inst = Reflect.construct(Base, args || [], Object.getPrototypeOf(self).constructor);
  for (var k in inst) {
    if (Object.prototype.hasOwnProperty.call(inst, k)) self[k] = inst[k];
  }
  return inst;
}

function BasePage() {
  callSuper($falcon.Page, this, arguments);
  this.falconOnTokens = [];
  this.timeoutTokens = [];
}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onLoad = function (o) {
  log('BasePage.onLoad');
  this.options = o;
};
BasePage.prototype.onShow = function () {
  log('BasePage.onShow, $root=' + (this.$root ? 'yes' : 'no'));
};
BasePage.prototype.onUnload = function () { log('BasePage.onUnload'); };
BasePage.prototype.beforeVueInstantiate = function (Vue) {
  log('beforeVueInstantiate CALLED, Vue=' + typeof Vue);
  try {
    Vue.prototype.$testMark = 'browser-probe';
    log('Vue.prototype patched');
  } catch (e) { log('patch err ' + e); }
};

function App() { callSuper($falcon.App, this, arguments); }
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;

App.prototype.onLaunch = function (o) {
  log('*** onLaunch CALLED ***');
  var dw = 960, sw = 960, sh = 266;
  try {
    if ($falcon.env && $falcon.env.screenWidth) sw = $falcon.env.screenWidth;
    if ($falcon.env && $falcon.env.screenHeight) sh = $falcon.env.screenHeight;
    log('env: ' + sw + 'x' + sh);
  } catch (e) { log('env err ' + e); }

  try { this.setViewPort(sw); log('setViewPort(' + sw + ')'); }
  catch (e) { log('setViewPort err ' + e); }

  try {
    $falcon.useDefaultBasePageClass(BasePage);
    log('BasePage registered');
  } catch (e) { log('reg err ' + e); }

  log('app keys: ' + Object.getOwnPropertyNames(this).join(','));
  log('proto keys: ' + Object.getOwnPropertyNames($falcon.App.prototype).join(','));
};

App.prototype.onShow = function () { log('app.onShow, keys=' + Object.getOwnPropertyNames(this).join(',')); };
App.prototype.onHide = function () { log('app.onHide'); };
App.prototype.onDestroy = function () { log('app.onDestroy'); };

$falcon.__AppClazz = App;
log('registered');

export default App;
export { App, BasePage };
