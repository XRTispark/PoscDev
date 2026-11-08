// 探针 v8：拦截 Object.assign，打印框架传给它的实参
function log(m) { try { console.warn('[BR8] ' + m); } catch (e) {} }
log('v8 start');

var _assign = Object.assign;
Object.assign = function (target) {
  try {
    var parts = [];
    for (var i = 0; i < arguments.length; i++) {
      var a = arguments[i];
      var t = (a === null) ? 'null' : (typeof a);
      var ks = '';
      if (a && typeof a === 'object') {
        try { ks = '{' + Object.getOwnPropertyNames(a).slice(0, 12).join(',') + '}'; } catch (e) { ks = '?'; }
      } else if (typeof a === 'function') {
        ks = '{fn}';
      }
      parts.push(i + ': ' + t + ks);
    }
    log('Object.assign(' + parts.join(' | ') + ')');
  } catch (e) {}
  return _assign.apply(this, arguments);
};

class BasePage extends $falcon.Page {
  constructor() { super(); this.__tokens = []; log('BasePage ctor'); }
  onLoad(o) { log('BasePage.onLoad'); }
  onShow() { log('BasePage.onShow, $root=' + (this.$root ? 'yes' : 'no')); }
  onHide() { log('BasePage.onHide'); }
  onUnload() { log('BasePage.onUnload'); }
}

class App extends $falcon.App {
  constructor() {
    super();
    log('App ctor keys=' + Object.getOwnPropertyNames(this).join(','));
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

$falcon.__AppClazz = App;
log('registered');

export default App;
export { App, BasePage };
