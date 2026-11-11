import { B as BasePage } from './base-page-bd62aef9.js';

// ============================================================================
// 浏览器页面
//
// 关键结构（照搬 test(x7p 浏览器) 的 index.js）：
//   1. 组件选项对象 _exports = script，再补 render / staticRenderFns / _compiled /
//      _scopeId / themes / style / __file
//   2. default 导出的是 **Page 子类**，不是组件对象
//   3. Page.onLoad 里调用 this.setRootComponent(IndexComponent)
// ============================================================================

const DEFAULT_URL = 'https://news.ycombinator.com/';

const BOOKMARKS = [
  { label: '百度', name: '百度', url: 'https://m.baidu.com/' },
  { label: 'Bing', name: 'Bing', url: 'https://cn.bing.com/' },
  { label: '知乎', name: '知乎', url: 'https://www.zhihu.com/' },
  { label: 'HN', name: 'Hacker News', url: 'https://news.ycombinator.com/' },
  { label: 'GitHub', name: 'GitHub', url: 'https://github.com/' },
  { label: 'MDN', name: 'MDN', url: 'https://developer.mozilla.org/' }
];

function normalizeUrl(url) {
  const value = `${url || ''}`.trim();
  if (!value) return DEFAULT_URL;
  if (value === 'baidu') return DEFAULT_URL;
  if (value === 'bing') return 'https://cn.bing.com/';
  if (value.indexOf('://') >= 0 || value.indexOf('about:') === 0) return value;
  if (/\s/.test(value) || value.indexOf('.') < 0) {
    return `https://m.baidu.com/s?word=${encodeURIComponent(value)}`;
  }
  return `https://${value}`;
}

function htmlToText(html) {
  if (!html) return '';
  let t = String(html);
  t = t.replace(/<script[\s\S]*?<\/script>/gi, ' ');
  t = t.replace(/<style[\s\S]*?<\/style>/gi, ' ');
  t = t.replace(/<noscript[\s\S]*?<\/noscript>/gi, ' ');
  t = t.replace(/<head[\s\S]*?<\/head>/gi, ' ');
  t = t.replace(/<!--[\s\S]*?-->/g, ' ');
  t = t.replace(/<br\s*\/?>/gi, '\n');
  t = t.replace(/<\/(p|div|li|tr|h[1-6])>/gi, '\n');
  t = t.replace(/<[^>]+>/g, '');
  t = t.replace(/&nbsp;/gi, ' ');
  t = t.replace(/&lt;/gi, '<');
  t = t.replace(/&gt;/gi, '>');
  t = t.replace(/&quot;/gi, '"');
  t = t.replace(/&#39;/gi, "'");
  t = t.replace(/&amp;/gi, '&');
  t = t.replace(/&#(\d+);/g, (m, n) => {
    try { return String.fromCharCode(parseInt(n, 10)); } catch (e) { return ''; }
  });
  t = t.replace(/[ \t\u00a0]+/g, ' ');
  t = t.replace(/[ ]*\n[ ]*/g, '\n');
  t = t.replace(/\n{3,}/g, '\n\n');
  // JSON 包装里常出现字面 \n / \t 转义
  t = t.replace(/\\r\\n/g, '\n');
  t = t.replace(/\\n/g, '\n');
  t = t.replace(/\\t/g, ' ');
  t = t.replace(/\\"/g, '"');
  t = t.replace(/[ ]*\n[ ]*/g, '\n');
  t = t.replace(/\n{3,}/g, '\n\n');
  t = t.trim();
  if (t.length > 3000) t = t.substring(0, 3000) + '\n\n[内容已截断]';
  return t;
}

function extractTitle(html) {
  const m = String(html || '').match(/<title[^>]*>([\s\S]*?)<\/title>/i);
  if (!m) return '';
  const t = htmlToText(m[1]);
  return t ? t.substring(0, 60) : '';
}

// ---- 组件选项 --------------------------------------------------------------
var script = {
  name: 'index',

  data() {
    return {
      mode: 'home',
      currentUrl: '',
      pageTitle: '',
      pageText: '',
      errorMsg: '',
      bookmarks: BOOKMARKS
    };
  },

  mounted() {
    console.warn('[browser] index mounted');
    // 自动抓一次默认页，验证网络链路（设备无 input 命令，无法脚本点击）
    const self = this;
    setTimeout(function () {
      try { self.fetchPage(DEFAULT_URL); } catch (e) { console.warn('[browser] auto fetch err ' + e); }
    }, 600);
  },

  onShow() {
    console.warn('[browser] index onShow');
  },

  methods: {
    goHome() {
      this.mode = 'home';
      this.currentUrl = '';
      this.pageText = '';
      this.errorMsg = '';
    },

    open(item) {
      this.fetchPage(item.url);
    },

    reload() {
      if (this.currentUrl) this.fetchPage(this.currentUrl);
    },

    setError(msg) {
      this.errorMsg = msg;
      this.mode = 'error';
      console.warn('[browser] error: ' + msg);
    },

    fetchPage(rawUrl) {
      const url = normalizeUrl(rawUrl);
      this.currentUrl = url;
      this.mode = 'loading';
      this.pageText = '';
      this.errorMsg = '';

      let req = null;
      try { req = $falcon.jsapi['http.request']; } catch (e) {}

      if (typeof req !== 'function') {
        this.setError('http.request 不可用');
        return;
      }

      console.warn('[browser] fetch ' + url);

      try {
        const ret = req({
          url: url,
          method: 'GET',
          headers: { 'User-Agent': 'Mozilla/5.0 (Linux; Android 10)' },
          timeout: 20000
        }, (res) => {
          this.handleResponse(res);
        });

        if (ret && typeof ret.then === 'function') {
          ret.then((res) => this.handleResponse(res))
             .catch((e) => this.setError('请求失败: ' + e));
        }
      } catch (e) {
        this.setError('请求异常: ' + e);
      }
    },

    handleResponse(res) {
      if (!res) { this.setError('空响应'); return; }

      let body = '';
      if (typeof res === 'string') body = res;
      else if (typeof res.body === 'string') body = res.body;
      else if (typeof res.data === 'string') body = res.data;
      else if (typeof res.content === 'string') body = res.content;
      else {
        try { body = JSON.stringify(res); } catch (e) { body = `${res}`; }
      }

      console.warn('[browser] raw response len=' + body.length);

      // http.request 可能返回 JSON 包装：{"result":"<html>..."} 之类
      const trimmed = body.trim();
      if (trimmed.charAt(0) === '{' || trimmed.charAt(0) === '[') {
        try {
          const obj = JSON.parse(trimmed);
          const cand = [obj.result, obj.body, obj.data, obj.content, obj.html, obj.text];
          for (let i = 0; i < cand.length; i++) {
            if (typeof cand[i] === 'string' && cand[i].length > 20) {
              body = cand[i];
              console.warn('[browser] unwrapped json field #' + i + ' len=' + body.length);
              break;
            }
          }
        } catch (e) {
          console.warn('[browser] not json: ' + e);
        }
      }

      if (!body || body.length < 20) { this.setError('响应过短或网络错误'); return; }

      const text = htmlToText(body);
      if (!text) { this.setError('无法解析页面内容'); return; }

      this.pageTitle = extractTitle(body);
      this.pageText = text;
      this.mode = 'page';
      console.warn('[browser] rendered ' + text.length + ' chars');
    }
  }
};

// ---- 样式 ------------------------------------------------------------------
var style_0 = { '_': {
  'browser': {
    width: '100%', height: '100%',
    display: 'flex', flexDirection: 'column',
    backgroundColor: '#0d1b2a'
  },
  'topbar': {
    display: 'flex', flexDirection: 'column',
    backgroundColor: '#1b263b'
  },
  'topbar-row': {
    display: 'flex', flexDirection: 'row',
    height: '46px', alignItems: 'center'
  },
  'nav-btn': {
    width: '86px', height: '36px',
    backgroundColor: '#415a77', borderRadius: '8px',
    marginLeft: '8px',
    display: 'flex', alignItems: 'center', justifyContent: 'center'
  },
  'nav-btn-text': { fontSize: '17px', color: '#e0e1dd', textAlign: 'center' },
  'url-bar': {
    flex: 1, height: '34px',
    backgroundColor: '#0d1b2a', borderRadius: '8px',
    marginLeft: '8px', marginRight: '8px', paddingLeft: '12px',
    display: 'flex', alignItems: 'center'
  },
  'url-text': { fontSize: '14px', color: '#778da3', lines: 1 },
  'content': { flex: 1, backgroundColor: '#0d1b2a' },
  'scroll': { flex: 1, paddingLeft: '14px', paddingRight: '14px', paddingTop: '10px' },
  'section-title': { fontSize: '17px', color: '#e0e1dd', height: '32px' },
  'bm-item': {
    display: 'flex', flexDirection: 'row', height: '46px',
    backgroundColor: '#1b263b', alignItems: 'center',
    borderBottomWidth: '1px', borderBottomStyle: 'solid', borderBottomColor: '#2a3a52'
  },
  'bm-badge': {
    width: '58px', height: '30px', backgroundColor: '#415a77',
    borderRadius: '6px', marginLeft: '12px',
    display: 'flex', alignItems: 'center', justifyContent: 'center'
  },
  'bm-badge-text': { fontSize: '13px', color: '#e0e1dd', textAlign: 'center' },
  'bm-info': { flex: 1, marginLeft: '12px', display: 'flex', flexDirection: 'column' },
  'bm-name': { fontSize: '15px', color: '#e0e1dd' },
  'bm-url': { fontSize: '11px', color: '#778da3', lines: 1 },
  'center-box': {
    flex: 1, display: 'flex', flexDirection: 'column',
    alignItems: 'center', justifyContent: 'center'
  },
  'big-text': { fontSize: '22px', color: '#e0e1dd' },
  'sub-text': { fontSize: '13px', color: '#778da3', marginTop: '10px' },
  'page-title': { fontSize: '17px', color: '#e0e1dd', marginBottom: '8px' },
  'page-text': { fontSize: '15px', color: '#c9d1d9', lineHeight: '24px' }
} };

// ---- render ----------------------------------------------------------------
var render = function () {
  var _vm = this;
  var _h = _vm.$createElement;
  var _c = _vm._self._c || _h;

  var topbar = _c('div', { staticClass: ['topbar'] }, [
    _c('div', { staticClass: ['topbar-row'] }, [
      _c('div', {
        staticClass: ['nav-btn'],
        on: { click: _vm.goHome }
      }, [_c('text', { staticClass: ['nav-btn-text'], on: { click: _vm.goHome } }, [_vm._v('主页')])]),
      _c('div', { staticClass: ['url-bar'] }, [
        _c('text', { staticClass: ['url-text'] }, [_vm._v(_vm._s(_vm.mode === 'home' ? '主页' : _vm.currentUrl))])
      ]),
      _c('div', {
        staticClass: ['nav-btn'],
        on: { click: _vm.reload }
      }, [_c('text', { staticClass: ['nav-btn-text'], on: { click: _vm.reload } }, [_vm._v('刷新')])])
    ])
  ]);

  var body;
  if (_vm.mode === 'home') {
    var items = [_c('text', { staticClass: ['section-title'] }, [_vm._v('书签')])];
    for (var i = 0; i < _vm.bookmarks.length; i++) {
      items.push(_c('div', {
        staticClass: ['bm-item'],
        on: { click: function () { _vm.open(_vm.bookmarks[i]); } }
      }, [
        _c('div', {
          staticClass: ['bm-badge'],
          on: { click: function () { _vm.open(_vm.bookmarks[i]); } }
        }, [_c('text', {
          staticClass: ['bm-badge-text'],
          on: { click: function () { _vm.open(_vm.bookmarks[i]); } }
        }, [_vm._v(_vm._s(_vm.bookmarks[i].label))])]),
        _c('div', { staticClass: ['bm-info'] }, [
          _c('text', { staticClass: ['bm-name'] }, [_vm._v(_vm._s(_vm.bookmarks[i].name))]),
          _c('text', { staticClass: ['bm-url'] }, [_vm._v(_vm._s(_vm.bookmarks[i].url))])
        ])
      ]));
    }
    body = _c('div', { staticClass: ['content'] }, [
      _c('scroller', { staticClass: ['scroll'] }, items)
    ]);
  } else if (_vm.mode === 'loading') {
    body = _c('div', { staticClass: ['content'] }, [
      _c('div', { staticClass: ['center-box'] }, [
        _c('text', { staticClass: ['big-text'] }, [_vm._v('加载中...')]),
        _c('text', { staticClass: ['sub-text'] }, [_vm._v(_vm._s(_vm.currentUrl))])
      ])
    ]);
  } else if (_vm.mode === 'error') {
    body = _c('div', { staticClass: ['content'] }, [
      _c('div', { staticClass: ['center-box'] }, [
        _c('text', { staticClass: ['big-text'] }, [_vm._v('加载失败')]),
        _c('text', { staticClass: ['sub-text'] }, [_vm._v(_vm._s(_vm.errorMsg))]),
        _c('div', { staticClass: ['nav-btn'], on: { click: _vm.reload } }, [
          _c('text', { staticClass: ['nav-btn-text'], on: { click: _vm.reload } }, [_vm._v('重试')])
        ])
      ])
    ]);
  } else {
    body = _c('div', { staticClass: ['content'] }, [
      _c('scroller', { staticClass: ['scroll'] }, [
        _c('text', { staticClass: ['page-title'] }, [_vm._v(_vm._s(_vm.pageTitle || '网页'))]),
        _c('text', { staticClass: ['page-text'] }, [_vm._v(_vm._s(_vm.pageText))])
      ])
    ]);
  }

  return _c('div', { staticClass: ['browser'] }, [topbar, body]);
};

var staticRenderFns = [];

// ---- 组装组件（照参考实现）--------------------------------------------------
const __file = 'pages/index/index.js';
const _scopeId = 'data-v-browser';

const _exports = script;
_exports.render = render;
_exports.staticRenderFns = staticRenderFns;
_exports._compiled = true;
_exports._scopeId = _scopeId;
_exports.themes = {};
_exports.style = Object.assign({}, style_0['_']);
_exports.__file = __file;

var IndexComponent = _exports;

class PageIndex extends BasePage {
  constructor() {
    super();
  }

  onLoad(options) {
    super.onLoad(options);
    this.setRootComponent(IndexComponent);
  }
}

export { PageIndex as default };
