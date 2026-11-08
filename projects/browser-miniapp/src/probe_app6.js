// 探针 v6：补齐 $meta / BasePageClass / pageMods 约定
function log(m) { try { console.warn('[BR6] ' + m); } catch (e) {} }
log('v6 start');

function BasePage() {
  var inst = Reflect.construct($falcon.Page, arguments, new.target || BasePage);
  return inst;
}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onLoad = function (o) { log('BasePage.onLoad'); };
BasePage.prototype.onShow = function () { log('BasePage.onShow'); };
BasePage.prototype.onUnload = function () { log('BasePage.onUnload'); };

function App() {
  var inst = Reflect.construct($falcon.App, arguments, new.target || App);
  return inst;
}
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;

App.prototype.onLaunch = function (o) {
  log('*** onLaunch ***');
  try { this.setViewPort(960); log('setViewPort ok'); } catch (e) { log('setViewPort ' + e); }
  log('this keys=' + Object.getOwnPropertyNames(this).join('|'));
};
App.prototype.onShow = function () { log('onShow'); };
App.prototype.onHide = function () { log('onHide'); };
App.prototype.onDestroy = function () { log('onDestroy'); };

// ---- 静态约定：$meta / BasePageClass / pageMods ---------------------------
try {
  App.$meta = {
    appid: ($falcon.$_appInfo && $falcon.$_appInfo.appId) || '8001793132491307',
    appName: 'browser',
    version: '1.0.0'
  };
  log('App.$meta set');
} catch (e) { log('$meta err ' + e); }

try {
  App.BasePageClass = BasePage;
  App.pageMods = {};
  log('App.BasePageClass / pageMods set');
} catch (e) { log('static err ' + e); }

try {
  $falcon.useDefaultBasePageClass(BasePage);
  log('useDefaultBasePageClass ok');
} catch (e) { log('useDefault err ' + e); }

$falcon.__AppClazz = App;
log('registered; own props of App: ' + Object.getOwnPropertyNames(App).join('|'));

export default App;
export { App, BasePage };
