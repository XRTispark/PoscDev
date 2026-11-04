// ===== Browser Miniapp - ES5 Single Bundle =====
// $falcon and bridge are provided by device runtime
// All code is ES5 compatible

// ===== BasePage (ES5, prototype inheritance) =====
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


// ===== Page Component (compiled from Vue, ES5) =====

var __indexComponent = {
  _compiled: true,
  _scopeId: 'data-v-93509772',
  staticRenderFns: [],
  render: function() {
    with(this){return _c('div',{staticClass:"browser"},[_c('div',{staticClass:"topbar"},[_c('div',{staticClass:"nav-btn",on:{"click":goHome}},[_c('text',{staticClass:"nav-btn-text",on:{"click":goHome}},[_v("主页")])]),_v(" "),_c('div',{staticClass:"url-bar"},[_c('text',{staticClass:"url-text"},[_v(_s(displayUrl))])]),_v(" "),_c('div',{staticClass:"nav-btn",on:{"click":reload}},[_c('text',{staticClass:"nav-btn-text",on:{"click":reload}},[_v("刷新")])])]),_v(" "),(mode === 'home')?_c('div',{staticClass:"content"},[_c('div',{staticClass:"section-header"},[_c('text',{staticClass:"section-title"},[_v("书签")])]),_v(" "),_c('div',{staticClass:"bookmark-scroll"},[_l((bookmarks),function(bm){return _c('div',{key:bm.url,staticClass:"bm-item",on:{"click":function($event){return visit(bm)}}},[_c('div',{staticClass:"bm-label-box",on:{"click":function($event){return visit(bm)}}},[_c('text',{staticClass:"bm-label",on:{"click":function($event){return visit(bm)}}},[_v(_s(bm.label))])]),_v(" "),_c('div',{staticClass:"bm-info",on:{"click":function($event){return visit(bm)}}},[_c('text',{staticClass:"bm-name",on:{"click":function($event){return visit(bm)}}},[_v(_s(bm.name))]),_v(" "),_c('text',{staticClass:"bm-url",on:{"click":function($event){return visit(bm)}}},[_v(_s(bm.url))])])])}),_v(" "),_c('div',{staticClass:"footer-hint"},[_c('text',{staticClass:"footer-text"},[_v("点击书签访问网页")])])],2)]):_e(),_v(" "),(mode === 'loading')?_c('div',{staticClass:"content"},[_c('div',{staticClass:"loading-box"},[_c('text',{staticClass:"loading-text"},[_v("加载中...")]),_v(" "),_c('text',{staticClass:"loading-url"},[_v(_s(currentUrl))])])]):_e(),_v(" "),(mode === 'page')?_c('div',{staticClass:"content"},[_c('div',{staticClass:"page-scroll"},[_c('text',{staticClass:"page-content"},[_v(_s(pageContent))])])]):_e(),_v(" "),(mode === 'error')?_c('div',{staticClass:"content"},[_c('div',{staticClass:"error-box"},[_c('text',{staticClass:"error-title"},[_v("加载失败")]),_v(" "),_c('text',{staticClass:"error-url"},[_v(_s(currentUrl))]),_v(" "),_c('text',{staticClass:"error-detail"},[_v(_s(errorMsg))]),_v(" "),_c('div',{staticClass:"retry-btn",on:{"click":reload}},[_c('text',{staticClass:"retry-text",on:{"click":reload}},[_v("重试")])])])]):_e(),_v(" "),_c('div',{staticClass:"bottombar"},_l((quickLinks),function(bm){return _c('div',{key:bm.url,staticClass:"quick-btn",on:{"click":function($event){return visitQuick(bm)}}},[_c('text',{staticClass:"quick-text",on:{"click":function($event){return visitQuick(bm)}}},[_v(_s(bm.label))])])}),0)])}
  },
  name: 'index',
  data: function() {
    return {
      mode: 'home',
      currentUrl: '',
      pageContent: '',
      errorMsg: '',
      bookmarks: [
        { label: '百度', name: '百度搜索', url: 'http://www.baidu.com' },
        { label: 'Bing', name: 'Bing搜索', url: 'http://cn.bing.com' },
        { label: '知乎', name: '知乎首页', url: 'http://www.zhihu.com' },
        { label: '微博', name: '微博热搜', url: 'http://m.weibo.cn' },
        { label: 'HN', name: 'Hacker News', url: 'https://news.ycombinator.com' },
        { label: 'GH', name: 'GitHub', url: 'https://github.com' },
        { label: 'MDN', name: 'MDN文档', url: 'https://developer.mozilla.org' },
        { label: '示例', name: 'Example.com', url: 'http://example.com' }
      ],
      quickLinks: [
        { label: '百度', url: 'http://www.baidu.com' },
        { label: 'Bing', url: 'http://cn.bing.com' },
        { label: '知乎', url: 'http://www.zhihu.com' },
        { label: 'HN', url: 'https://news.ycombinator.com' },
        { label: '示例', url: 'http://example.com' }
      ]
    }
  },

  computed: {
    displayUrl: function() {
      if (this.mode === 'home') return '浏览器主页'
      if (this.mode === 'loading') return '加载中...'
      return this.currentUrl
    }
  },

  methods: {
    goHome: function() {
      this.mode = 'home'
      this.currentUrl = ''
      this.pageContent = ''
      this.errorMsg = ''
    },

    visit: function(bm) {
      this.currentUrl = bm.url
      this.mode = 'loading'
      this.pageContent = ''
      this.errorMsg = ''
      this.fetchPage(bm.url)
    },

    visitQuick: function(bm) {
      this.currentUrl = bm.url
      this.mode = 'loading'
      this.pageContent = ''
      this.errorMsg = ''
      this.fetchPage(bm.url)
    },

    reload: function() {
      if (this.currentUrl) {
        this.mode = 'loading'
        this.pageContent = ''
        this.errorMsg = ''
        this.fetchPage(this.currentUrl)
      }
    },

    fetchPage: function(url) {
      var self = this
      var settled = false

      if (typeof bridge === 'undefined' || !bridge.execShell) {
        self.errorMsg = 'bridge不可用。浏览器需要libjsapi_bridge.so支持，请在LoliCVi环境中运行，或将此页面添加到LoliCVi应用中。'
        self.mode = 'error'
        return
      }

      var cmd = 'curl -s -L --max-time 15 -k -A "Mozilla/5.0 (Linux; Android 10)" "' + url + '"'

      function onSuccess(output) {
        if (settled) return
        settled = true
        var text = String(output || '')
        if (text.length > 20) {
          self.pageContent = self.extractText(text)
          if (self.pageContent.length > 0) {
            self.mode = 'page'
          } else {
            self.errorMsg = '页面内容为空或无法解析'
            self.mode = 'error'
          }
        } else {
          self.errorMsg = '空响应或网络错误'
          self.mode = 'error'
        }
      }

      function onError(msg) {
        if (settled) return
        settled = true
        self.errorMsg = msg
        self.mode = 'error'
      }

      try {
        var ret = bridge.execShell(cmd, onSuccess)

        if (typeof ret === 'string' && ret.length > 0) {
          onSuccess(ret)
        } else if (ret && typeof ret === 'object' && ret.output) {
          onSuccess(ret.output)
        }

        setTimeout(function() {
          onError('请求超时（18秒），请检查网络连接')
        }, 18000)
      } catch (e) {
        try {
          var output = bridge.execShell(cmd)
          if (output && String(output).length > 20) {
            onSuccess(output)
          } else {
            onError('execShell返回空: ' + (e.message || String(e)))
          }
        } catch (e2) {
          onError('execShell错误: ' + (e2.message || String(e2)))
        }
      }
    },

    extractText: function(html) {
      if (!html) return ''
      var text = String(html)

      text = text.replace(/<script[\s\S]*?<\/script>/gi, '')
      text = text.replace(/<style[\s\S]*?<\/style>/gi, '')
      text = text.replace(/<!--[\s\S]*?-->/g, '')
      text = text.replace(/<noscript[\s\S]*?<\/noscript>/gi, '')

      text = text.replace(/<br\s*\/?>/gi, '\n')
      text = text.replace(/<\/p>/gi, '\n')
      text = text.replace(/<\/div>/gi, '\n')
      text = text.replace(/<\/li>/gi, '\n')
      text = text.replace(/<\/h[1-6]>/gi, '\n')
      text = text.replace(/<\/tr>/gi, '\n')

      text = text.replace(/<[^>]+>/g, '')

      text = text.replace(/&nbsp;/g, ' ')
      text = text.replace(/&lt;/g, '<')
      text = text.replace(/&gt;/g, '>')
      text = text.replace(/&amp;/g, '&')
      text = text.replace(/&quot;/g, '"')
      text = text.replace(/&#39;/g, "'")
      text = text.replace(/&hellip;/g, '...')
      text = text.replace(/&mdash;/g, '-')
      text = text.replace(/&ndash;/g, '-')
      text = text.replace(/&#(\d+);/g, function(m, code) {
        return String.fromCharCode(parseInt(code, 10))
      })

      text = text.replace(/[ \t]+/g, ' ')
      text = text.replace(/ \n/g, '\n')
      text = text.replace(/\n /g, '\n')
      text = text.replace(/\n{3,}/g, '\n\n')
      text = text.replace(/^\n+/, '')
      text = text.replace(/\n+$/, '')

      if (text.length > 5000) {
        text = text.substring(0, 5000) + '\n\n[内容已截断]'
      }

      return text
    }
  }
};


// ===== Inline CSS =====
var __pageCSS = '\n\n.browser {\n  width: 100%;\n  height: 100%;\n  flex-direction: column;\n  background-color: #0d1b2a;\n}\n\n/* ====== 顶部导航栏 ====== */\n.topbar {\n  flex-direction: row;\n  height: 50px;\n  background-color: #1b263b;\n  border-bottom: 2px solid #415a77;\n  align-items: center;\n}\n\n.nav-btn {\n  width: 90px;\n  height: 40px;\n  background-color: #415a77;\n  border-radius: 8px;\n  align-items: center;\n  justify-content: center;\n  margin-left: 8px;\n}\n\n.nav-btn:active {\n  background-color: #586d92;\n}\n\n.nav-btn-text {\n  font-size: 18px;\n  color: #e0e1dd;\n  font-weight: 600;\n}\n\n.url-bar {\n  flex: 1;\n  height: 36px;\n  background-color: #0d1b2a;\n  border-radius: 8px;\n  margin: 0 8px;\n  padding: 0 12px;\n  flex-direction: row;\n  align-items: center;\n}\n\n.url-text {\n  font-size: 16px;\n  color: #778da3;\n  flex: 1;\n  lines: 1;\n}\n\n/* ====== 内容区域 ====== */\n.content {\n  flex: 1;\n  background-color: #0d1b2a;\n}\n\n.section-header {\n  height: 30px;\n  background-color: #1b263b;\n  padding: 0 16px;\n  flex-direction: row;\n  align-items: center;\n}\n\n.section-title {\n  font-size: 18px;\n  color: #e0e1dd;\n  font-weight: 700;\n}\n\n/* ====== 书签列表 ====== */\n.bookmark-scroll {\n  flex: 1;\n}\n\n.bm-item {\n  flex-direction: row;\n  height: 42px;\n  background-color: #1b263b;\n  border-bottom: 1px solid #2a3a52;\n  align-items: center;\n}\n\n.bm-item:active {\n  background-color: #2a3a52;\n}\n\n.bm-label-box {\n  width: 56px;\n  height: 32px;\n  background-color: #415a77;\n  border-radius: 6px;\n  margin-left: 12px;\n  align-items: center;\n  justify-content: center;\n}\n\n.bm-label {\n  font-size: 16px;\n  color: #e0e1dd;\n  font-weight: 700;\n}\n\n.bm-info {\n  flex: 1;\n  margin-left: 12px;\n  flex-direction: row;\n  align-items: center;\n}\n\n.bm-name {\n  font-size: 16px;\n  color: #e0e1dd;\n  font-weight: 600;\n  width: 120px;\n}\n\n.bm-url {\n  font-size: 13px;\n  color: #778da3;\n  flex: 1;\n}\n\n.footer-hint {\n  height: 40px;\n  align-items: center;\n  justify-content: center;\n}\n\n.footer-text {\n  font-size: 14px;\n  color: #415a77;\n}\n\n/* ====== 加载中 ====== */\n.loading-box {\n  flex: 1;\n  align-items: center;\n  justify-content: center;\n}\n\n.loading-text {\n  font-size: 24px;\n  color: #e0e1dd;\n  margin-bottom: 12px;\n}\n\n.loading-url {\n  font-size: 14px;\n  color: #778da3;\n}\n\n/* ====== 网页内容 ====== */\n.page-scroll {\n  flex: 1;\n  padding: 12px 16px;\n}\n\n.page-content {\n  font-size: 16px;\n  color: #c9d1d9;\n  line-height: 24px;\n}\n\n/* ====== 错误提示 ====== */\n.error-box {\n  flex: 1;\n  align-items: center;\n  justify-content: center;\n  padding: 0 24px;\n}\n\n.error-title {\n  font-size: 24px;\n  color: #e94560;\n  font-weight: 700;\n  margin-bottom: 12px;\n}\n\n.error-url {\n  font-size: 14px;\n  color: #778da3;\n  margin-bottom: 12px;\n}\n\n.error-detail {\n  font-size: 14px;\n  color: #a0a0a0;\n  line-height: 20px;\n  text-align: center;\n  margin-bottom: 24px;\n}\n\n.retry-btn {\n  width: 200px;\n  height: 50px;\n  background-color: #e94560;\n  border-radius: 10px;\n  align-items: center;\n  justify-content: center;\n}\n\n.retry-btn:active {\n  background-color: #c73851;\n}\n\n.retry-text {\n  font-size: 20px;\n  color: #ffffff;\n  font-weight: 700;\n}\n\n/* ====== 底部快捷栏 ====== */\n.bottombar {\n  flex-direction: row;\n  height: 40px;\n  background-color: #1b263b;\n  border-top: 2px solid #415a77;\n  align-items: center;\n  padding: 0 4px;\n}\n\n.quick-btn {\n  flex: 1;\n  height: 32px;\n  background-color: #415a77;\n  border-radius: 6px;\n  margin: 0 4px;\n  align-items: center;\n  justify-content: center;\n}\n\n.quick-btn:active {\n  background-color: #586d92;\n}\n\n.quick-text {\n  font-size: 15px;\n  color: #e0e1dd;\n  font-weight: 600;\n}\n';

// ===== App Entry (ES5) =====
// App entry - ES5 version using prototype inheritance
// $falcon and bridge are provided by device runtime as globals

// Set up window/process globals if not already defined by runtime
try {
  if (typeof window === 'undefined') {
    var g = (typeof globalThis !== 'undefined') ? globalThis : (typeof global !== 'undefined') ? global : {};
    g.window = {
      requestAnimationFrame: function(cb) { return setTimeout(cb, 16); },
      cancelAnimationFrame: function(id) { clearTimeout(id); }
    };
  }
} catch (e) {}

try {
  if (typeof process === 'undefined') {
    var g2 = (typeof globalThis !== 'undefined') ? globalThis : (typeof global !== 'undefined') ? global : {};
    g2.process = { env: { NODE_ENV: 'production' } };
  }
} catch (e) {}

function App() {
  $falcon.App.call(this);
}
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;

App.prototype.onLaunch = function(options) {
  $falcon.App.prototype.onLaunch.call(this, options);

  var designWidth = 960;
  var screenWidth = 960;
  var screenHeight = 266;

  try {
    if ($falcon.env && $falcon.env.screenWidth) {
      screenWidth = $falcon.env.screenWidth;
      if ($falcon.env.screenHeight) {
        screenHeight = $falcon.env.screenHeight;
      }
      designWidth = screenWidth;
    }
  } catch (err) {
    if (typeof console !== 'undefined') {
      console.log('viewport detect failed: ' + err);
    }
  }

  try {
    this.setViewPort(designWidth);
  } catch (err) {
    if (typeof console !== 'undefined') {
      console.log('setViewPort failed: ' + err);
    }
  }

  this.screenInfo = {
    renderWidth: designWidth,
    renderHeight: screenHeight,
    screenWidth: screenWidth,
    screenHeight: screenHeight,
    designWidth: designWidth
  };

  $falcon.useDefaultBasePageClass(BasePage);

  this.__pages = {
    'pages/index/index.vue': 'index'
  };
};

App.prototype.onShow = function() {
  $falcon.App.prototype.onShow.call(this);
};

App.prototype.onHide = function() {
  $falcon.App.prototype.onHide.call(this);
};

App.prototype.onDestroy = function() {
  $falcon.App.prototype.onDestroy.call(this);
};


// ===== Module Loader =====
var __bundleModules = {
  'pages/index/index.vue': function() {
    var mod = { default: __indexComponent };
    return mod;
  },
  './base-page.js': function() {
    return { BasePage: BasePage, default: BasePage };
  },
  './base-c3e32094.js': function() {
    return { BasePage: BasePage, default: BasePage };
  },
  'base-6b8d48b2.js': function() {
    return { BasePage: BasePage, default: BasePage };
  }
};

function __loadModule(path) {
  var factory = __bundleModules[path];
  if (factory) return factory();
  return null;
}

// ===== CSS Injection =====
try {
  if (typeof $falcon !== 'undefined' && $falcon.addStyle) {
    $falcon.addStyle(__pageCSS);
  }
} catch (e) {}

try {
  if (typeof $falcon !== 'undefined' && $falcon.injectStyle) {
    $falcon.injectStyle(__pageCSS);
  }
} catch (e) {}

// ===== Export App =====
try {
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = App;
    module.exports.default = App;
  }
} catch (e) {}
