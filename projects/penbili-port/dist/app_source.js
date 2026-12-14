// BasePage - ES5 version using prototype inheritance
// Replaces ES6 class hierarchy with constructor + Object.create pattern

var DEBUG = false;

function _collectFalconEventIds(name, callback) {
  var evtList = $falcon.eventMap[name];
  if (evtList) {
    if (callback) {
      var i;
      for (i = 0; i < evtList.length; i++) {
        if (evtList[i].callback === callback || evtList[i].id === callback) {
          return [evtList[i].id];
        }
      }
    } else {
      var result = [];
      for (i = 0; i < evtList.length; i++) {
        result.push(evtList[i].id);
      }
      return result;
    }
  }
  return [];
}

function _arrayHas(arr, val) {
  var i;
  for (i = 0; i < arr.length; i++) {
    if (arr[i] === val) return true;
  }
  return false;
}

function _arrayRemove(arr, val) {
  var idx = arr.indexOf(val);
  if (idx !== -1) {
    arr.splice(idx, 1);
  }
}

function _arrayClear(arr) {
  arr.length = 0;
}

function PageRes() {
  $falcon.Page.call(this);
  this.falconOnTokens = [];
  this.timeoutTokens = [];
  this.intervalTokens = [];
}
PageRes.prototype = Object.create($falcon.Page.prototype);
PageRes.prototype.constructor = PageRes;

PageRes.prototype.on = function(name, callback) {
  var token = $falcon.on(name, callback);
  this.falconOnTokens.push([token, name]);
  return token;
};

PageRes.prototype.off = function(name, callback) {
  var falconOnTokens2 = [];
  var idsWillRemoved = _collectFalconEventIds(name, callback);
  var i, pair;
  for (i = 0; i < this.falconOnTokens.length; i++) {
    pair = this.falconOnTokens[i];
    if (!_arrayHas(idsWillRemoved, pair[0])) {
      falconOnTokens2.push(pair);
    }
  }
  this.falconOnTokens = falconOnTokens2;
  $falcon.off(name, callback);
};

PageRes.prototype.trigger = function(name, options) {
  $falcon.trigger(name, options);
};

PageRes.prototype.setTimeout = function(func, ms) {
  var self = this;
  var token = setTimeout(function() {
    _arrayRemove(self.timeoutTokens, token);
    func();
  }, ms);
  this.timeoutTokens.push(token);
  return token;
};

PageRes.prototype.setInterval = function(func, ms) {
  var token = setInterval(func, ms);
  this.intervalTokens.push(token);
  return token;
};

PageRes.prototype.clearTimeout = function(token) {
  _arrayRemove(this.timeoutTokens, token);
  clearTimeout(token);
};

PageRes.prototype.clearInterval = function(token) {
  _arrayRemove(this.intervalTokens, token);
  clearInterval(token);
};

PageRes.prototype.release = function() {
  var i, pair, token;
  for (i = 0; i < this.falconOnTokens.length; i++) {
    pair = this.falconOnTokens[i];
    $falcon.off(pair[1], pair[0]);
  }
  _arrayClear(this.falconOnTokens);
  for (i = 0; i < this.timeoutTokens.length; i++) {
    token = this.timeoutTokens[i];
    clearTimeout(token);
  }
  _arrayClear(this.timeoutTokens);
  for (i = 0; i < this.intervalTokens.length; i++) {
    token = this.intervalTokens[i];
    clearInterval(token);
  }
  _arrayClear(this.intervalTokens);
};

function BasePage() {
  PageRes.call(this);
}
BasePage.prototype = Object.create(PageRes.prototype);
BasePage.prototype.constructor = BasePage;

BasePage.prototype.sleep = function(ms) {
  var self = this;
  return new Promise(function(resolve) {
    self.setTimeout(function() {
      resolve();
    }, ms);
  });
};

BasePage.prototype.onLoad = function(options) {
  PageRes.prototype.onLoad.call(this, options);
  this.options = options;
};

BasePage.prototype.onNewOptions = function(options) {
  PageRes.prototype.onNewOptions.call(this, options);
  this.options = options;
};

BasePage.prototype.onShow = function() {
  PageRes.prototype.onShow.call(this);
  if (this.$root && this.$root.onShow) {
    this.$root.onShow();
  }
};

BasePage.prototype.onHide = function() {
  PageRes.prototype.onHide.call(this);
  if (this.$root && this.$root.onHide) {
    this.$root.onHide();
  }
};

BasePage.prototype.onUnload = function() {
  try {
    PageRes.prototype.onUnload.call(this);
    if (this.$root && this.$root.onUnload) {
      this.$root.onUnload();
    }
  } finally {
    if (this.release) {
      this.release();
    }
  }
};

BasePage.prototype.beforeVueInstantiate = function(Vue) {
  try {
    var g = (typeof globalThis !== 'undefined') ? globalThis : (typeof global !== 'undefined') ? global : this;
    Vue.prototype.$workspace = g.$workspace;
    Vue.prototype.$appid = g.$appid;
  } catch (err) {
    if (typeof console !== 'undefined') {
      console.log(err);
    }
  }
};


﻿// 探针页面：检查设备注入的 bridge 上有哪些模块、Video 有哪些方法
// 用于确认移植接口是否成立

var __indexComponent = {
  name: 'index',
  data: function () {
    return {
      line1: 'probing...',
      line2: '',
      line3: ''
    };
  },
  mounted: function () {
    var info = [];
    try {
      info.push('bridge=' + (typeof bridge));
      var keys = [];
      if (typeof bridge === 'object' && bridge) {
        for (var k in bridge) { keys.push(k); }
      }
      info.push('modules=[' + keys.join(',') + ']');
    } catch (e) {
      info.push('bridge err:' + e);
    }
    this.line1 = info.join(' ');

    var m = [];
    var v = null;
    try {
      v = (typeof bridge === 'object' && bridge) ? bridge.Video : null;
      if (v && typeof v === 'object') {
        for (var k2 in v) { m.push(k2); }
      }
    } catch (e2) {
      m.push('ERR:' + e2);
    }
    this.line2 = 'Video(' + (typeof v) + ')[' + m.length + ']:' + m.join(',');

    try {
      var env = $falcon.env || {};
      this.line3 = 'viewport=' + env.screenWidth + 'x' + env.screenHeight;
    } catch (e3) {
      this.line3 = 'env err:' + e3;
    }

    console.warn('[PROBE] ' + this.line1);
    console.warn('[PROBE] ' + this.line2);
    console.warn('[PROBE] ' + this.line3);
  },
  render: function () {
    var self = this;
    var line1 = self.line1;
    var line2 = self.line2;
    var line3 = self.line3;
    return _c('div', { staticClass: 'probe' }, [
      _c('text', { staticClass: 't' }, [_v(_s(line1))]),
      _c('text', { staticClass: 't' }, [_v(_s(line2))]),
      _c('text', { staticClass: 't' }, [_v(_s(line3))])
    ]);
  },
  staticRenderFns: []
};


// app.js — 最小可用版：先确保 App 能被实例化并跑 onLaunch

var isSingleJsBundle = true;

function App() {
  console.warn('[PROBE] App ctor invoked');
  try {
    $falcon.App.call(this);
    console.warn('[PROBE] super ctor ok');
  } catch (e) {
    console.warn('[PROBE] super ctor err: ' + e);
  }
  this.__pages = { 'pages/index/index.vue': 'index' };
}
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;

App.prototype.onLaunch = function (options) {
  console.warn('[PROBE] >>> onLaunch CALLED');
  try {
    $falcon.App.prototype.onLaunch.call(this, options);
    console.warn('[PROBE] super onLaunch ok');
  } catch (e) {
    console.warn('[PROBE] super onLaunch err: ' + e);
  }
  try {
    var w = 960;
    if ($falcon.env && $falcon.env.screenWidth) { w = $falcon.env.screenWidth; }
    this.setViewPort(w);
    console.warn('[PROBE] setViewPort ok w=' + w);
  } catch (e2) {
    console.warn('[PROBE] setViewPort err: ' + e2);
  }
  try {
    $falcon.useDefaultBasePageClass(BasePage);
    console.warn('[PROBE] useDefaultBasePageClass ok');
  } catch (e3) {
    console.warn('[PROBE] useDefaultBasePageClass err: ' + e3);
  }
  try {
    console.warn('[PROBE] env=' + JSON.stringify($falcon.env || {}));
  } catch (e4) {}
};

App.prototype.onShow = function () {
  console.warn('[PROBE] >>> onShow');
  try { $falcon.App.prototype.onShow.call(this); } catch (e) {}
};
App.prototype.onHide = function () {
  console.warn('[PROBE] >>> onHide');
  try { $falcon.App.prototype.onHide.call(this); } catch (e) {}
};
App.prototype.onDestroy = function () {
  console.warn('[PROBE] >>> onDestroy');
  try { $falcon.App.prototype.onDestroy.call(this); } catch (e) {}
};

// 导出给框架
var __AppClazz = App;

function __loadModuleDefault(name) {
  console.warn('[PROBE] __loadModuleDefault(' + name + ')');
  if (typeof __indexComponent !== 'undefined') {
    return __indexComponent;
  }
  return null;
}

try {
  globalThis['window'] = {
    requestAnimationFrame: function (cb) { return setTimeout(cb, 16); },
    cancelAnimationFrame: function (id) { clearTimeout(id); }
  };
} catch (e) {}

try {
  globalThis['process'] = { env: { NODE_ENV: 'production' } };
} catch (e) {}

console.warn('[PROBE] app.js loaded ok, App=' + (typeof __AppClazz));
