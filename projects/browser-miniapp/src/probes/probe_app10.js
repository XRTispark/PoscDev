// 探针 v10：绕过 onLaunch 卡点，初始化放 onShow；补齐 $data/$mvvmEnv/$nextTick
function log(m) { try { console.warn('[BRA] ' + m); } catch (e) {} }
log('v10 start');

class BasePage extends $falcon.Page {
  constructor() { super(); this.__tokens = []; log('BasePage ctor'); }
  onLoad(o) { log('BasePage.onLoad'); }
  onShow() { log('BasePage.onShow'); }
  onHide() { log('BasePage.onHide'); }
  onUnload() { log('BasePage.onUnload'); }
}

class App extends $falcon.App {
  constructor() {
    super();
    // 框架 mvvm 环境要求的成员
    this.$data = {};
    this.$mvvmEnv = {};
    this.$nextTick = function (fn) { try { setTimeout(fn, 0); } catch (e) {} };
    this.$pageMap = {};
    this.$meta = {
      appid: ($falcon.$_appInfo && $falcon.$_appInfo.appId) || '8001793132491307'
    };
    log('ctor done, keys=' + Object.getOwnPropertyNames(this).join(','));
  }

  onLaunch(o) {
    log('onLaunch (may be blocked)');
    try { this.__init(); } catch (e) { log('init in onLaunch err ' + e); }
  }

  onShow() {
    log('onShow -> running __init');
    try { this.__init(); } catch (e) { log('init err ' + e); }
  }

  onHide() { log('onHide'); }
  onDestroy() { log('onDestroy'); }

  __init() {
    if (this.__inited) { log('already init'); return; }
    this.__inited = true;
    var sw = ($falcon.env && $falcon.env.screenWidth) || 960;
    var sh = ($falcon.env && $falcon.env.screenHeight) || 266;
    log('init: env ' + sw + 'x' + sh);
    try { this.setViewPort(sw); log('setViewPort ok'); } catch (e) { log('svp ' + e); }
    try { $falcon.useDefaultBasePageClass(BasePage); log('BasePage registered'); } catch (e) { log('reg ' + e); }

    // 探测 jsapi 网络能力
    try {
      var keys = Object.getOwnPropertyNames($falcon.jsapi);
      log('jsapi(' + keys.length + '): ' + keys.slice(0, 20).join(','));
    } catch (e) { log('jsapi err ' + e); }
  }
}

var _App = App;
function AppWrapper() {
  var inst = Reflect.construct(_App, arguments, new.target || AppWrapper);
  try { $falcon.$app = inst; } catch (e) {}
  return inst;
}
AppWrapper.prototype = Object.create(_App.prototype);
AppWrapper.prototype.constructor = AppWrapper;

$falcon.__AppClazz = AppWrapper;
log('registered');

export default AppWrapper;
export { AppWrapper as App, BasePage };
