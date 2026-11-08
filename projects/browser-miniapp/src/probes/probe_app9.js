// 探针 v9：框架的 atom[25] 显示 $app / $page 是关键挂载点
function log(m) { try { console.warn('[BR9] ' + m); } catch (e) {} }
log('v9 start');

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
    this.$meta = {
      appid: ($falcon.$_appInfo && $falcon.$_appInfo.appId) || '8001793132491307',
      appName: 'browser'
    };
    this.$pageMap = {};
    log('App ctor; own keys=' + Object.getOwnPropertyNames(this).join(','));
  }

  onLaunch(o) {
    log('*** onLaunch ***');
    var sw = ($falcon.env && $falcon.env.screenWidth) || 960;
    try { this.setViewPort(sw); log('setViewPort ok'); } catch (e) { log('svp ' + e); }
    try { $falcon.useDefaultBasePageClass(BasePage); log('BasePage registered'); } catch (e) { log('reg ' + e); }
  }
  onShow() { log('onShow'); }
  onHide() { log('onHide'); }
  onDestroy() { log('onDestroy'); }
}

// 框架约定：App 类 + 实例都要可达
$falcon.__AppClazz = App;

// 包装成能被框架 new 的类，并在实例化后把自己登记到 $falcon.$app
var _AppOrig = App;
function AppWrapper() {
  var inst = Reflect.construct(_AppOrig, arguments, new.target || AppWrapper);
  try {
    $falcon.$app = inst;
    log('set $falcon.$app');
  } catch (e) { log('$app err ' + e); }
  return inst;
}
AppWrapper.prototype = Object.create(_AppOrig.prototype);
AppWrapper.prototype.constructor = AppWrapper;

$falcon.__AppClazz = AppWrapper;
log('registered AppWrapper');

export default AppWrapper;
export { AppWrapper as App, BasePage };
