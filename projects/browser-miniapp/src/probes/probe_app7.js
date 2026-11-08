// 探针 v7：直接用 ES6 class extends（设备 QuickJS 2020-07 完整支持）
function log(m) { try { console.warn('[BR7] ' + m); } catch (e) {} }
log('v7 start');

class BasePage extends $falcon.Page {
  constructor() {
    super();
    this.__tokens = [];
    log('BasePage ctor');
  }
  onLoad(o) { log('BasePage.onLoad'); super.onLoad && super.onLoad(o); }
  onShow() { log('BasePage.onShow, $root=' + (this.$root ? 'yes' : 'no')); }
  onHide() { log('BasePage.onHide'); }
  onUnload() { log('BasePage.onUnload'); }
  beforeVueInstantiate(Vue) { log('beforeVueInstantiate, Vue=' + typeof Vue); }
}

class App extends $falcon.App {
  constructor() {
    super();
    log('App ctor, keys=' + Object.getOwnPropertyNames(this).join(','));
  }

  onLaunch(o) {
    log('*** onLaunch ***');
    var sw = ($falcon.env && $falcon.env.screenWidth) || 960;
    var sh = ($falcon.env && $falcon.env.screenHeight) || 266;
    log('env ' + sw + 'x' + sh);
    try { this.setViewPort(sw); log('setViewPort ok'); } catch (e) { log('setViewPort err ' + e); }
    try { $falcon.useDefaultBasePageClass(BasePage); log('BasePage registered'); }
    catch (e) { log('reg err ' + e); }
    log('this keys=' + Object.getOwnPropertyNames(this).join(','));
  }

  onShow() { log('onShow'); }
  onHide() { log('onHide'); }
  onDestroy() { log('onDestroy'); }
}

$falcon.__AppClazz = App;
log('registered');

export default App;
export { App, BasePage };
