// ============================================================================
// browser-miniapp — 页面组件（index）
//
// 这是一个 Vue 组件选项对象，框架会用 createVueClass 把它实例化。
// 不依赖 vue-template-compiler 的 render 函数，直接手写 render（用 h 语义）。
// ============================================================================

function log(m) {
  try { if (typeof console !== 'undefined' && console.warn) console.warn('[page] ' + m); } catch (e) {}
}

var BOOKMARKS = [
  { label: '百度', name: '百度搜索', url: 'http://www.baidu.com' },
  { label: 'Bing', name: 'Bing 搜索', url: 'http://cn.bing.com' },
  { label: '知乎', name: '知乎', url: 'http://www.zhihu.com' },
  { label: '微博', name: '微博', url: 'http://m.weibo.cn' },
  { label: 'HN', name: 'Hacker News', url: 'https://news.ycombinator.com' },
  { label: 'GitHub', name: 'GitHub', url: 'https://github.com' },
  { label: 'MDN', name: 'MDN 文档', url: 'https://developer.mozilla.org' }
];

var PAGE_CSS = '' +
  '.browser{width:100%;height:100%;display:flex;flex-direction:column;background-color:#0d1b2a;}' +
  '.topbar{display:flex;flex-direction:row;height:48px;background-color:#1b263b;' +
  'border-bottom:2px solid #415a77;align-items:center;}' +
  '.nav-btn{width:86px;height:38px;background-color:#415a77;border-radius:8px;' +
  'display:flex;align-items:center;justify-content:center;margin-left:8px;}' +
  '.nav-text{font-size:18px;color:#e0e1dd;text-align:center;}' +
  '.url-bar{flex:1;height:36px;background-color:#0d1b2a;border-radius:8px;' +
  'margin-left:8px;margin-right:8px;padding-left:12px;' +
  'display:flex;align-items:center;}' +
  '.url-text{font-size:15px;color:#778da3;lines:1;}' +
  '.content{flex:1;background-color:#0d1b2a;}' +
  '.scroll{flex:1;padding:10px 14px;}' +
  '.title{font-size:20px;color:#e0e1dd;}' +
  '.item{display:flex;flex-direction:row;height:46px;background-color:#1b263b;' +
  'border-bottom:1px solid #2a3a52;align-items:center;}' +
  '.badge{width:58px;height:32px;background-color:#415a77;border-radius:6px;' +
  'margin-left:12px;display:flex;align-items:center;justify-content:center;}' +
  '.badge-text{font-size:15px;color:#e0e1dd;text-align:center;}' +
  '.item-body{flex:1;margin-left:12px;display:flex;flex-direction:column;}' +
  '.item-name{font-size:16px;color:#e0e1dd;}' +
  '.item-url{font-size:12px;color:#778da3;lines:1;}' +
  '.hint{font-size:14px;color:#415a77;height:36px;text-align:center;}' +
  '.status{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;}' +
  '.status-text{font-size:22px;color:#e0e1dd;}' +
  '.status-sub{font-size:13px;color:#778da3;margin-top:10px;}' +
  '.article{font-size:16px;color:#c9d1d9;line-height:26px;}' +
  '.bottombar{display:flex;flex-direction:row;height:44px;background-color:#1b263b;' +
  'border-top:2px solid #415a77;align-items:center;}' +
  '.quick{flex:1;height:34px;background-color:#415a77;border-radius:6px;' +
  'margin-left:4px;margin-right:4px;display:flex;align-items:center;justify-content:center;}' +
  '.quick-text{font-size:14px;color:#e0e1dd;text-align:center;}';

// ---- HTML -> 纯文本 -----------------------------------------------------------
function htmlToText(html) {
  if (!html) return '';
  var t = String(html);

  t = t.replace(/<script[\s\S]*?<\/script>/gi, ' ');
  t = t.replace(/<style[\s\S]*?<\/style>/gi, ' ');
  t = t.replace(/<!--[\s\S]*?-->/g, ' ');
  t = t.replace(/<noscript[\s\S]*?<\/noscript>/gi, ' ');
  t = t.replace(/<head[\s\S]*?<\/head>/gi, ' ');

  t = t.replace(/<br\s*\/?>/gi, '\n');
  t = t.replace(/<\/p>/gi, '\n\n');
  t = t.replace(/<\/div>/gi, '\n');
  t = t.replace(/<\/li>/gi, '\n');
  t = t.replace(/<\/h[1-6]>/gi, '\n\n');
  t = t.replace(/<\/tr>/gi, '\n');
  t = t.replace(/<[^>]+>/g, '');

  t = t.replace(/&nbsp;/gi, ' ');
  t = t.replace(/&lt;/gi, '<');
  t = t.replace(/&gt;/gi, '>');
  t = t.replace(/&quot;/gi, '"');
  t = t.replace(/&#39;/gi, "'");
  t = t.replace(/&amp;/gi, '&');
  t = t.replace(/&hellip;/gi, '...');
  t = t.replace(/&mdash;/gi, '-');
  t = t.replace(/&#(\d+);/g, function (m, n) {
    try { return String.fromCharCode(parseInt(n, 10)); } catch (e) { return ''; }
  });

  t = t.replace(/[ \t\u00a0]+/g, ' ');
  t = t.replace(/[ ]*\n[ ]*/g, '\n');
  t = t.replace(/\n{3,}/g, '\n\n');
  t = t.replace(/^\s+/, '');
  t = t.replace(/\s+$/, '');

  if (t.length > 4000) t = t.substring(0, 4000) + '\n\n[内容已截断]';
  return t;
}

// ---- 组件 ---------------------------------------------------------------------
var __indexComponent = {
  name: 'index',
  _compiled: true,
  _scopeId: 'data-v-browser',

  data: function () {
    return {
      mode: 'home',        // home | loading | page | error
      currentUrl: '',
      pageTitle: '',
      pageText: '',
      errorMsg: '',
      bookmarks: BOOKMARKS,
      quickLinks: BOOKMARKS.slice(0, 4)
    };
  },

  computed: {
    displayUrl: function () {
      if (this.mode === 'home') return '主页';
      if (this.mode === 'loading') return '加载中: ' + this.currentUrl;
      return this.currentUrl;
    }
  },

  methods: {
    goHome: function () {
      this.mode = 'home';
      this.currentUrl = '';
      this.pageText = '';
      this.errorMsg = '';
    },

    visit: function (bm) {
      this.fetchPage(bm.url);
    },

    reload: function () {
      if (this.currentUrl) this.fetchPage(this.currentUrl);
    },

    setError: function (msg) {
      this.errorMsg = msg;
      this.mode = 'error';
      log('error: ' + msg);
    },

    fetchPage: function (url) {
      var self = this;
      self.currentUrl = url;
      self.mode = 'loading';
      self.pageText = '';
      self.errorMsg = '';

      var api = null;
      try { api = $falcon.jsapi['http.request']; } catch (e) {}

      if (typeof api !== 'function') {
        self.setError('http.request 不可用');
        return;
      }

      var cmds = 'wget -q -O - --timeout=20 "' + url + '" 2>/dev/null';
      log('fetch ' + url + ' via ' + cmds);

      try {
        var ret = api({
          url: url,
          method: 'GET',
          headers: { 'User-Agent': 'Mozilla/5.0 (Linux; Android 10)' },
          timeout: 20000,
          optional: {}
        }, function (res) {
          log('http.request cb: ' + typeof res + ' ' + (res ? String(res).substring(0, 80) : ''));
          self.__onResponse(res);
        });

        if (ret && typeof ret.then === 'function') {
          ret.then(function (res) { self.__onResponse(res); })
             .catch(function (e) { self.setError('请求失败: ' + e); });
        }
      } catch (e) {
        self.setError('请求异常: ' + e);
      }
    },

    __onResponse: function (res) {
      var self = this;
      if (!res) { self.setError('空响应'); return; }

      var body = '';
      if (typeof res === 'string') {
        body = res;
      } else if (res.body) {
        body = res.body;
      } else if (res.data) {
        body = res.data;
      } else if (res.raw) {
        body = res.raw;
      } else {
        try { body = JSON.stringify(res); } catch (e) { body = String(res); }
      }

      log('response len=' + body.length);
      if (!body || body.length < 20) { self.setError('响应过短或网络错误'); return; }

      var text = htmlToText(body);
      if (!text) { self.setError('无法解析页面内容'); return; }

      // 抽出标题
      var m = String(body).match(/<title[^>]*>([\s\S]*?)<\/title>/i);
      self.pageTitle = m ? String(m[1]).substring(0, 80) : '';
      self.pageText = text;
      self.mode = 'page';
      log('rendered ' + text.length + ' chars');
    }
  },

  render: function () {
    var h = this.$createElement || this._c;
    if (!h) return null;

    var topbar = h('div', { staticClass: 'topbar' }, [
      h('div', { staticClass: 'nav-btn', on: { click: this.goHome } }, [
        h('text', { staticClass: 'nav-text' }, '主页')
      ]),
      h('div', { staticClass: 'url-bar' }, [
        h('text', { staticClass: 'url-text' }, this.displayUrl)
      ]),
      h('div', { staticClass: 'nav-btn', on: { click: this.reload } }, [
        h('text', { staticClass: 'nav-text' }, '刷新')
      ])
    ]);

    var body = null;
    if (this.mode === 'home') {
      var items = [];
      for (var i = 0; i < this.bookmarks.length; i++) {
        var bm = this.bookmarks[i];
        (function (b) {
          items.push(h('div', { staticClass: 'item', on: { click: function () { this.visit(b); } } }, [
            h('div', { staticClass: 'badge' }, [h('text', { staticClass: 'badge-text' }, b.label)]),
            h('div', { staticClass: 'item-body' }, [
              h('text', { staticClass: 'item-name' }, b.name),
              h('text', { staticClass: 'item-url' }, b.url)
            ])
          ]));
        })(bm);
      }
      body = h('div', { staticClass: 'content' }, [
        h('div', { staticClass: 'scroll' }, [
          h('text', { staticClass: 'title' }, '书签')
        ].concat(items).concat([
          h('text', { staticClass: 'hint' }, '点击书签访问网页')
        ]))
      ]);
    } else if (this.mode === 'loading') {
      body = h('div', { staticClass: 'content' }, [
        h('div', { staticClass: 'status' }, [
          h('text', { staticClass: 'status-text' }, '加载中...'),
          h('text', { staticClass: 'status-sub' }, this.currentUrl)
        ])
      ]);
    } else if (this.mode === 'error') {
      body = h('div', { staticClass: 'content' }, [
        h('div', { staticClass: 'status' }, [
          h('text', { staticClass: 'status-text' }, '加载失败'),
          h('text', { staticClass: 'status-sub' }, this.currentUrl),
          h('text', { staticClass: 'status-sub' }, this.errorMsg),
          h('div', { staticClass: 'nav-btn', on: { click: this.reload } }, [
            h('text', { staticClass: 'nav-text' }, '重试')
          ])
        ])
      ]);
    } else {
      body = h('div', { staticClass: 'content' }, [
        h('div', { staticClass: 'scroll' }, [
          h('text', { staticClass: 'title' }, this.pageTitle || '网页'),
          h('text', { staticClass: 'article' }, this.pageText)
        ])
      ]);
    }

    var parts = [];
    for (var k = 0; k < this.quickLinks.length; k++) {
      var q = this.quickLinks[k];
      (function (b) {
        parts.push(h('div', { staticClass: 'quick', on: { click: function () { this.visit(b); } } }, [
          h('text', { staticClass: 'quick-text' }, b.label)
        ]));
      })(q);
    }
    var bottombar = h('div', { staticClass: 'bottombar' }, parts);

    return h('div', { staticClass: 'browser' }, [topbar, body, bottombar]);
  }
};

if (typeof $falcon !== 'undefined' && $falcon.addStyle) {
  try { $falcon.addStyle(PAGE_CSS); } catch (e) {}
}

export default __indexComponent;
export { __indexComponent };
