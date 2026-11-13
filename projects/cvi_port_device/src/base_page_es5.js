// =====================================================================
// BasePage（ES5，原型链继承）
// 与设备上已验证的 browser-miniapp 版本保持一致
// =====================================================================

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
      var j;
      for (j = 0; j < evtList.length; j++) {
        result.push(evtList[j].id);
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

PageRes.prototype.on = function (name, callback) {
  var token = $falcon.on(name, callback);
  this.falconOnTokens.push([token, name]);
  return token;
};

PageRes.prototype.off = function (name, callback) {
  var kept = [];
  var removed = _collectFalconEventIds(name, callback);
  var i, pair;
  for (i = 0; i < this.falconOnTokens.length; i++) {
    pair = this.falconOnTokens[i];
    if (!_arrayHas(removed, pair[0])) {
      kept.push(pair);
    }
  }
  this.falconOnTokens = kept;
  $falcon.off(name, callback);
};

PageRes.prototype.trigger = function (name, options) {
  $falcon.trigger(name, options);
};

PageRes.prototype.setTimeout = function (func, ms) {
  var self = this;
  var token = setTimeout(function () {
    _arrayRemove(self.timeoutTokens, token);
    func();
  }, ms);
  this.timeoutTokens.push(token);
  return token;
};

PageRes.prototype.setInterval = function (func, ms) {
  var token = setInterval(func, ms);
  this.intervalTokens.push(token);
  return token;
};

PageRes.prototype.clearTimeout = function (token) {
  _arrayRemove(this.timeoutTokens, token);
  clearTimeout(token);
};

PageRes.prototype.clearInterval = function (token) {
  _arrayRemove(this.intervalTokens, token);
  clearInterval(token);
};

PageRes.prototype.release = function () {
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

BasePage.prototype.sleep = function (ms) {
  var self = this;
  return new Promise(function (resolve) {
    self.setTimeout(function () {
      resolve();
    }, ms);
  });
};

BasePage.prototype.onLoad = function (options) {
  PageRes.prototype.onLoad.call(this, options);
  this.options = options;
};

BasePage.prototype.onNewOptions = function (options) {
  PageRes.prototype.onNewOptions.call(this, options);
  this.options = options;
};

BasePage.prototype.onShow = function () {
  PageRes.prototype.onShow.call(this);
  if (this.$root && this.$root.onShow) {
    this.$root.onShow();
  }
};

BasePage.prototype.onHide = function () {
  PageRes.prototype.onHide.call(this);
  if (this.$root && this.$root.onHide) {
    this.$root.onHide();
  }
};

BasePage.prototype.onUnload = function () {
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

BasePage.prototype.beforeVueInstantiate = function (Vue) {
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
