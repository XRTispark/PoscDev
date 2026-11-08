// 探针 v13：BR3 形态 + 检查 app context（$falcon.$app / initAppContext）
function log(m) { try { console.warn('[BRC] ' + m); } catch (e) {} }
log('v13 start');

// 先看框架暴露的上下文接口
try {
  log('typeof $falcon.initAppContext = ' + typeof $falcon.initAppContext);
  log('typeof $falcon.$app = ' + typeof $falcon.$app);
  log('typeof $falcon.launchApp = ' + typeof $falcon.launchApp);
  log('typeof $falcon.$_appInfo = ' + typeof $falcon.$_appInfo);
  if ($falcon.$_appInfo) {
    log('$_appInfo = ' + JSON.stringify($falcon.$_appInfo).substring(0, 200));
  }
} catch (e) { log('probe err ' + e); }

function App() { log('App ctor'); }
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;
App.prototype.onLaunch = function (o) {
  log('*** onLaunch ***');
  try { log('this.$app = ' + typeof this.$app + ' $falcon.$app=' + typeof $falcon.$app); } catch (e) {}
};
App.prototype.onShow = function () { log('onShow'); };
App.prototype.onHide = function () { log('onHide'); };
App.prototype.onDestroy = function () { log('onDestroy'); };

function BasePage() {}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;

$falcon.__AppClazz = App;
if (typeof globalThis !== 'undefined') globalThis.__AppClazz = App;
log('registered');

export default App;
export { App, BasePage };
