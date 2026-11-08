// 探针 v5：让框架自己 new，找出 $falcon.App 的正确继承姿势
function log(m) { try { console.warn('[BR5] ' + m); } catch (e) {} }

log('v5 start');

// 关键观察：$falcon.App / Page 是 ES class。ES5 传入 function + prototype 链，
// 框架 new App() 时，构造函数体执行 -> 但不会自动调用父 class 构造。
// 这里直接用 Reflect.construct 返回新对象，并让构造函数 return 它（JS 会采用返回对象）。
function makeAppClass() {
  function App() {
    var inst = Reflect.construct($falcon.App, arguments, new.target || App);
    log('App ctor: inst keys=' + Object.getOwnPropertyNames(inst).join(','));
    return inst;   // 返回 inst，new 表达式会用它
  }
  App.prototype = Object.create($falcon.App.prototype);
  App.prototype.constructor = App;
  return App;
}

var App = makeAppClass();

App.prototype.onLaunch = function (o) {
  log('*** onLaunch CALLED ***');
  var sw = ($falcon.env && $falcon.env.screenWidth) || 960;
  var sh = ($falcon.env && $falcon.env.screenHeight) || 266;
  log('env ' + sw + 'x' + sh);
  try { this.setViewPort(sw); log('setViewPort ok'); } catch (e) { log('setViewPort err ' + e); }
  log('this keys=' + Object.getOwnPropertyNames(this).join(','));
};

App.prototype.onShow = function () { log('onShow'); };
App.prototype.onHide = function () { log('onHide'); };
App.prototype.onDestroy = function () { log('onDestroy'); };

$falcon.__AppClazz = App;
log('registered, typeof App=' + typeof App);

export default App;
export { App };
