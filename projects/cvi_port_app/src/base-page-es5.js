// BasePage - ES5 兼容版
var DEBUG = false;

function _collectFalconEventIds(name, callback) {
  var evtList = $falcon.eventMap[name];
  if (evtList) {
    if (callback) {
      var index = -1;
      for (var i = 0; i < evtList.length; i++) {
        var item = evtList[i];
        if (item.callback === callback || item.id === callback) {
          index = i;
          break;
        }
      }
      if (index !== -1) {
        return [evtList[index].id];
      }
    } else {
      var ids = [];
      for (var j = 0; j < evtList.length; j++) {
        ids.push(evtList[j].id);
      }
      return ids;
    }
  }
  return [];
}

// PageRes 类
function PageRes() {
  $falcon.Page.call(this);
  this.falconOnTokens = [];
  this.timeoutTokens = {};
  this.intervalTokens = {};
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
  idsWillRemoved = idsWillRemoved.reduce(function(acc, id) { acc[id] = true; return acc; }, {});
  
  for (var i = 0; i < this.falconOnTokens.length; i++) {
    var token = this.falconOnTokens[i][0];
    var n = this.falconOnTokens[i][1];
    if (idsWillRemoved[token]) continue;
    falconOnTokens2.push([token, n]);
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
    delete self.timeoutTokens[token];
    func();
  }, ms);
  this.timeoutTokens[token] = true;
  return token;
};

PageRes.prototype.setInterval = function(func, ms) {
  var self = this;
  var token = setInterval(func, ms);
  this.intervalTokens[token] = true;
  return token;
};

PageRes.prototype.clearTimeout = function(token) {
  delete this.timeoutTokens[token];
  clearTimeout(token);
};

PageRes.prototype.clearInterval = function(token) {
  delete this.intervalTokens[token];
  clearInterval(token);
};

PageRes.prototype.release = function() {
  for (var i = 0; i < this.falconOnTokens.length; i++) {
    var t = this.falconOnTokens[i];
    $falcon.off(t[1], t[0]);
  }
  this.falconOnTokens.length = 0;
  
  for (var t in this.timeoutTokens) {
    clearTimeout(t);
  }
  this.timeoutTokens = {};
  
  for (var t in this.intervalTokens) {
    clearInterval(t);
  }
  this.intervalTokens = {};
};

// BasePage 类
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
    Vue.prototype.$workspace = globalThis.$workspace;
    Vue.prototype.$appid = globalThis.$appid;
  } catch (err) {
    console.log(err);
  }
};
