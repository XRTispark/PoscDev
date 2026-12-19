// ===== omorashi.org 词典笔客户端 - App 入口 =====

class PageRes extends $falcon.Page {
  constructor() {
    super();
    this.falconOnTokens = [];
    this.timeoutTokens = [];
    this.intervalTokens = [];
  }
  on(n, c) {
    var t = $falcon.on(n, c);
    this.falconOnTokens.push([t, n]);
    return t;
  }
  off(n, c) { $falcon.off(n, c); }
  trigger(n, o) { $falcon.trigger(n, o); }
  setTimeout(f, ms) {
    var t = setTimeout(f, ms);
    this.timeoutTokens.push(t);
    return t;
  }
  clearTimeout(t) { clearTimeout(t); }
  setInterval(f, ms) {
    var t = setInterval(f, ms);
    this.intervalTokens.push(t);
    return t;
  }
  clearInterval(t) { clearInterval(t); }
  release() {
    for (var i = 0; i < this.falconOnTokens.length; i++) {
      try { $falcon.off(this.falconOnTokens[i][1]); } catch (e) {}
    }
    this.falconOnTokens = [];
    for (var j = 0; j < this.timeoutTokens.length; j++) {
      try { clearTimeout(this.timeoutTokens[j]); } catch (e) {}
    }
    for (var k = 0; k < this.intervalTokens.length; k++) {
      try { clearInterval(this.intervalTokens[k]); } catch (e) {}
    }
    this.timeoutTokens = [];
    this.intervalTokens = [];
  }
}

class BasePage extends PageRes {
  constructor() { super(); }
  onLoad(o) {}
  onShow() {}
  onHide() {}
  onUnload() { this.release(); }
  beforeVueInstantiate() {}
}

class App extends $falcon.App {
  constructor() { super(); }
  onLaunch(options) {
    super.onLaunch(options);
    var w = 1020;
    try {
      if ($falcon.env && $falcon.env.screenWidth) w = $falcon.env.screenWidth;
    } catch (e) {}
    try {
      this.setViewPort(w);
      console.warn('[OM] setViewPort ' + w);
    } catch (e) {
      console.warn('[OM] setViewPort fail: ' + e);
    }
    try {
      $falcon.useDefaultBasePageClass(BasePage);
    } catch (e) {
      console.warn('[OM] useDefaultBasePageClass fail: ' + e);
    }
  }
  onShow() { super.onShow(); }
  onHide() { super.onHide(); }
  onDestroy() { super.onDestroy(); }
}

// 缺 meta 会黑屏
App.meta = {
  pages: { index: 'pages/index/index.js' },
  props: {},
  options: { style: { lessPaths: ['styles'] } }
};
App.meta.isSingleJsBundle = false;

$falcon.__AppClazz = App;

$falcon.__loadModuleDefault = async function (fileName) {
  var mod = await import('./' + fileName + '.js');
  return mod.default;
};

console.warn('[OM] app ready');
