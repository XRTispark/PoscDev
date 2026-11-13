// ===== BasePage / 页面基类 =====
function _collectFalconEventIds(name, cb) {
  var list = $falcon.eventMap && $falcon.eventMap[name];
  if (!list) return [];
  var out = [];
  for (var i = 0; i < list.length; i++) {
    if (!cb || list[i].callback === cb || list[i].id === cb) out.push(list[i].id);
  }
  return out;
}

class PageRes extends $falcon.Page {
  constructor() {
    super();
    this.falconOnTokens = [];
    this.timeoutTokens = [];
    this.intervalTokens = [];
  }
  on(name, cb) {
    var t = $falcon.on(name, cb);
    this.falconOnTokens.push([t, name]);
    return t;
  }
  off(name, cb) {
    $falcon.off(name, cb);
  }
  trigger(name, opt) { $falcon.trigger(name, opt); }
  setTimeout(fn, ms) {
    var t = setTimeout(fn, ms);
    this.timeoutTokens.push(t);
    return t;
  }
  clearTimeout(t) { clearTimeout(t); }
  setInterval(fn, ms) {
    var t = setInterval(fn, ms);
    this.intervalTokens.push(t);
    return t;
  }
  clearInterval(t) { clearInterval(t); }
  release() {
    for (var i = 0; i < this.falconOnTokens.length; i++) {
      try { $falcon.off(this.falconOnTokens[i][1]); } catch (e) {}
    }
    this.falconOnTokens = [];
    for (var j = 0; j < this.timeoutTokens.length; j++) { try { clearTimeout(this.timeoutTokens[j]); } catch (e) {} }
    for (var k = 0; k < this.intervalTokens.length; k++) { try { clearInterval(this.intervalTokens[k]); } catch (e) {} }
    this.timeoutTokens = [];
    this.intervalTokens = [];
  }
}

class BasePage extends PageRes {
  constructor() { super(); }
  onLoad(options) {
    this._subPages = this._subPages || {};
    if (this.$npage && this.$npage.setSupportBack) {
      try { this.$npage.setSupportBack(false); } catch (e) {}
    }
  }
  onNewOptions(options) {}
  onShow() {}
  onHide() {}
  onUnload() { this.release(); }
  beforeVueInstantiate() {}
}

// ===== App =====
class App extends $falcon.App {
  constructor() { super(); }
  onLaunch(options) {
    super.onLaunch(options);
    try {
      this.setViewPort(170);
      console.warn('[B] setViewPort ok');
    } catch (e) {
      console.warn('[B] setViewPort fail: ' + e);
    }
    $falcon.useDefaultBasePageClass(BasePage);
    console.warn('[B] launch done');
  }
  onShow() { super.onShow(); }
  onHide() { super.onHide(); }
  onDestroy() { super.onDestroy(); }
}

// ===== meta（缺它黑屏）=====
App.meta = {
  pages: { index: 'pages/index/index.js' },
  props: {},
  options: { style: { lessPaths: ['styles'] } }
};
App.meta.isSingleJsBundle = false;

// ===== 挂载 =====
$falcon.__AppClazz = App;

$falcon.__loadModuleDefault = async function (fileName) {
  var pagePath = './' + fileName + '.js';
  var mod = await import(pagePath);
  console.warn('[B] module loaded: ' + pagePath);
  return mod.default;
};

console.warn('[B] app.js ready');

