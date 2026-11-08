// 最小可用形态（与 BR3 等价，唯一差异：不在构造函数里碰 $data 等保留字段）
function log(m) { try { console.warn('[browser] ' + m); } catch (e) {} }

function App() {
  log('App ctor');
}
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;

App.prototype.onLaunch = function (o) {
  log('onLaunch');
};
App.prototype.onShow = function () {
  log('onShow');
};
App.prototype.onHide = function () { log('onHide'); };
App.prototype.onDestroy = function () { log('onDestroy'); };

function BasePage() {}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;
BasePage.prototype.onLoad = function () { log('BasePage.onLoad'); };
BasePage.prototype.onShow = function () { log('BasePage.onShow'); };
BasePage.prototype.onUnload = function () { log('BasePage.onUnload'); };

$falcon.__AppClazz = App;
if (typeof globalThis !== 'undefined') globalThis.__AppClazz = App;
log('registered');

export default App;
export { App, BasePage };
