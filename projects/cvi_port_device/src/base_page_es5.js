// =====================================================================
// BasePage
// 契约照抄设备上已实跑成功的 browser-miniapp 8.2.0（base-page-bd62aef9.js）
//   - class extends $falcon.Page
//   - 末尾 export { BasePage as B }
// =====================================================================

class BasePage extends $falcon.Page {
  constructor() {
    super();
    this.falconOnTokens = [];
    this.timeoutTokens = [];
    this.intervalTokens = [];
  }

  on(name, callback) {
    const token = $falcon.on(name, callback);
    this.falconOnTokens.push([token, name]);
    return token;
  }

  off(name, callback) {
    const removed = this._collectFalconEventIds(name, callback);
    this.falconOnTokens = this.falconOnTokens.filter(
      (pair) => removed.indexOf(pair[0]) === -1
    );
    $falcon.off(name, callback);
  }

  _collectFalconEventIds(name, callback) {
    const evtList = $falcon.eventMap[name];
    if (!evtList) return [];
    if (callback) {
      const found = evtList.find(
        (item) => item.callback === callback || item.id === callback
      );
      return found ? [found.id] : [];
    }
    return evtList.map((item) => item.id);
  }

  trigger(name, options) {
    $falcon.trigger(name, options);
  }

  setTimeout(func, ms) {
    const self = this;
    const token = setTimeout(() => {
      const i = self.timeoutTokens.indexOf(token);
      if (i !== -1) self.timeoutTokens.splice(i, 1);
      func();
    }, ms);
    this.timeoutTokens.push(token);
    return token;
  }

  setInterval(func, ms) {
    const token = setInterval(func, ms);
    this.intervalTokens.push(token);
    return token;
  }

  clearTimeout(token) {
    const i = this.timeoutTokens.indexOf(token);
    if (i !== -1) this.timeoutTokens.splice(i, 1);
    clearTimeout(token);
  }

  clearInterval(token) {
    const i = this.intervalTokens.indexOf(token);
    if (i !== -1) this.intervalTokens.splice(i, 1);
    clearInterval(token);
  }

  release() {
    this.falconOnTokens.forEach((pair) => $falcon.off(pair[1], pair[0]));
    this.falconOnTokens = [];
    this.timeoutTokens.forEach((t) => clearTimeout(t));
    this.timeoutTokens = [];
    this.intervalTokens.forEach((t) => clearInterval(t));
    this.intervalTokens = [];
  }

  sleep(ms) {
    return new Promise((resolve) => this.setTimeout(resolve, ms));
  }

  onLoad(options) {
    super.onLoad(options);
    this.options = options;
  }

  onNewOptions(options) {
    super.onNewOptions(options);
    this.options = options;
  }

  onShow() {
    super.onShow();
    if (this.$root && this.$root.onShow) this.$root.onShow();
  }

  onHide() {
    super.onHide();
    if (this.$root && this.$root.onHide) this.$root.onHide();
  }

  onUnload() {
    try {
      super.onUnload();
      if (this.$root && this.$root.onUnload) this.$root.onUnload();
    } finally {
      this.release();
    }
  }

  beforeVueInstantiate(Vue) {
    try {
      const g = typeof globalThis !== 'undefined' ? globalThis : this;
      Vue.prototype.$workspace = g.$workspace;
      Vue.prototype.$appid = g.$appid;
    } catch (err) {
      console.warn(err);
    }
  }
}

export { BasePage as B };

// 同时挂到全局：设备端 module 之间的 import 不可靠，
// 用全局桥接确保 app 模块拿到同一个类。
try {
  const bg = typeof globalThis !== 'undefined' ? globalThis : this;
  bg.__BasePage = BasePage;
  if (typeof $falcon !== 'undefined') $falcon.__BasePage = BasePage;
  console.warn('[cvi] BasePage exposed');
} catch (e) {
  console.warn('[cvi] BasePage expose failed: ' + e);
}
