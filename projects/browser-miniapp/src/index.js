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

const DEFAULT_URL = 'https://www.ruanyifeng.com/blog/';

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

// ---- 分页 ------------------------------------------------------------------
// 视口 960x266 逻辑像素：顶栏 46 + 标题 28 + 翻页条 38 = 112，正文区约 154px
// 行高 24px -> 每页 6 行；每视觉行按单元计（ASCII=1，中日韩=2），容量约 118 单元
const PAGE_LINES = 6;
const LINE_UNITS = 118;

function charUnits(ch) {
  return (ch.charCodeAt(0) >= 0x2e80) ? 2 : 1;
}

function paginateText(text) {
  const lines = String(text || '').split('\n');
  const pages = [];
  let buf = [];
  let used = 0;

  function flush() {
    if (buf.length) {
      pages.push(buf.join('\n'));
      buf = [];
      used = 0;
    }
  }

  for (let i = 0; i < lines.length; i++) {
    let line = lines[i];

    if (!line) {
      buf.push('');
      used += 1;
      if (used >= PAGE_LINES) flush();
      continue;
    }

    // 按视觉宽度折行
    while (line.length) {
      let units = 0;
      let cut = 0;
      for (; cut < line.length; cut++) {
        const u = charUnits(line.charAt(cut));
        if (units + u > LINE_UNITS) break;
        units += u;
      }
      if (cut === 0) cut = 1;

      buf.push(line.substring(0, cut));
      line = line.substring(cut);
      used += 1;
      if (used >= PAGE_LINES) flush();
    }
  }

  flush();
  if (!pages.length) pages.push('');
  return pages;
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
      pages: [],
      pageIndex: 0,
      errorMsg: '',
      bookmarks: BOOKMARKS
    };
  },

  computed: {
    // 当前页正文
    pageContent() {
      return this.pages.length ? this.pages[this.pageIndex] : '';
    },
    totalPages() {
      return this.pages.length || 1;
    },
    hasPrev() {
      return this.pageIndex > 0;
    },
    hasNext() {
      return this.pageIndex < this.pages.length - 1;
    }
  },

  mounted() {
    console.warn('[browser] index mounted');
    const self = this;
    setTimeout(function () {
      console.warn('[browser] ready, mode=' + self.mode + ' bookmarks=' + self.bookmarks.length);
    }, 300);
  },

  // 自检：自动翻页，用于无点击环境验证分页
  __selftest() {
    const self = this;
    console.warn('[browser] selftest: pages=' + self.pages.length);
    console.warn('[browser] p1 head=' + JSON.stringify(self.pages[0].substring(0, 36)));
    let i = 0;
    const timer = setInterval(function () {
      i++;
      self.nextPage();
      if (i >= 2 || !self.hasNext) {
        clearInterval(timer);
        console.warn('[browser] selftest stop at page ' + (self.pageIndex + 1) + '/' + self.totalPages);
        console.warn('[browser] p' + (self.pageIndex + 1) + ' head=' +
                     JSON.stringify(self.pageContent.substring(0, 36)));
        return;
      }
    }, 1200);
  },

  onShow() {
    console.warn('[browser] index onShow');
  },

  methods: {
    goHome() {
      this.mode = 'home';
      this.currentUrl = '';
      this.pageText = '';
      this.pages = [];
      this.pageIndex = 0;
      this.errorMsg = '';
    },

    prevPage() {
      if (this.pageIndex > 0) {
        this.pageIndex = this.pageIndex - 1;
        console.warn('[browser] page ' + (this.pageIndex + 1) + '/' + this.totalPages);
      }
    },

    nextPage() {
      if (this.pageIndex < this.pages.length - 1) {
        this.pageIndex = this.pageIndex + 1;
        console.warn('[browser] page ' + (this.pageIndex + 1) + '/' + this.totalPages);
      }
    },

    open(item) {
      // 兼容传入书签对象或 URL 字符串；地址为空时明确报错，避免静默无反应
      let url = '';
      if (item && typeof item === 'object') url = item.url;
      else if (typeof item === 'string') url = item;

      console.warn('[browser] open -> ' + JSON.stringify(url));

      if (!url) {
        this.setError('书签地址为空');
        return;
      }
      this.fetchPage(url);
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
      this.__doFetch(rawUrl, 0);
    },

    __doFetch(rawUrl, attempt) {
      const url = normalizeUrl(rawUrl);
      this.currentUrl = url;
      this.mode = 'loading';
      this.pages = [];
      this.pageIndex = 0;
      this.errorMsg = '';

      let req = null;
      try { req = $falcon.jsapi['http.request']; } catch (e) {}

      if (typeof req !== 'function') {
        this.setError('http.request 不可用');
        return;
      }

      console.warn('[browser] fetch ' + url + ' (attempt ' + (attempt + 1) + ')');

      const self = this;
      let settled = false;

      function onResult(res) {
        if (settled) return;
        settled = true;
        self.handleResponse(res, rawUrl, attempt);
      }

      try {
        const ret = req({
          url: url,
          method: 'GET',
          headers: { 'User-Agent': 'Mozilla/5.0 (Linux; Android 10)' },
          timeout: 45000
        }, onResult);

        if (ret && typeof ret.then === 'function') {
          ret.then(onResult).catch(function (e) {
            if (settled) return;
            settled = true;
            self.__retryOrFail(rawUrl, attempt, '请求失败: ' + e);
          });
        }
      } catch (e) {
        this.__retryOrFail(rawUrl, attempt, '请求异常: ' + e);
      }
    },

    __retryOrFail(rawUrl, attempt, msg) {
      if (attempt < 1) {
        console.warn('[browser] retry after: ' + msg);
        const self = this;
        setTimeout(function () { self.__doFetch(rawUrl, attempt + 1); }, 1500);
        return;
      }
      this.setError(msg);
    },

    handleResponse(res, rawUrl, attempt) {
      if (!res) {
        this.__retryOrFail(rawUrl, attempt, '空响应');
        return;
      }

      let body = '';
      if (typeof res === 'string') body = res;
      else if (typeof res.body === 'string') body = res.body;
      else if (typeof res.data === 'string') body = res.data;
      else if (typeof res.content === 'string') body = res.content;
      else {
        try { body = JSON.stringify(res); } catch (e) { body = `${res}`; }
      }

      console.warn('[browser] raw response len=' + body.length);

      // http.request 可能返回 JSON 包装：{"result":"<html>…"} 或 {"error":3,"result":"…"}
      const trimmed = body.trim();
      if (trimmed.charAt(0) === '{' || trimmed.charAt(0) === '[') {
        try {
          const obj = JSON.parse(trimmed);

          // 先判错：errorCode 28 = CURLE_OPERATION_TIMEDOUT，6 = 域名解析失败
          if (obj.error && obj.error !== 0) {
            let detail = '';
            try {
              const inner = JSON.parse(obj.result);
              detail = inner.errorMessage || '';
            } catch (e) {
              detail = typeof obj.result === 'string' ? obj.result.substring(0, 120) : '';
            }
            console.warn('[browser] http error ' + obj.error + ' ' + detail);
            this.__retryOrFail(rawUrl, attempt, '网络错误 ' + obj.error + '\n' + detail);
            return;
          }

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

      if (!body || body.length < 20) {
        this.__retryOrFail(rawUrl, attempt, '响应过短或网络错误');
        return;
      }

      const text = htmlToText(body);
      if (!text) { this.setError('无法解析页面内容'); return; }

      this.pageTitle = extractTitle(body);
      this.pageText = text;
      this.pages = paginateText(text);
      this.pageIndex = 0;
      this.mode = 'page';
      console.warn('[browser] rendered ' + text.length + ' chars in ' + this.pages.length + ' pages');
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
  'page-title': { fontSize: '16px', color: '#e0e1dd', height: '26px', lines: 1 },
  'page-body': { flex: 1, paddingLeft: '14px', paddingRight: '14px' },
  'page-text': { fontSize: '15px', color: '#c9d1d9', lineHeight: '24px', lines: 6 },
  'pager': {
    display: 'flex', flexDirection: 'row',
    height: '38px', alignItems: 'center',
    backgroundColor: '#1b263b',
    borderTopWidth: '2px', borderTopStyle: 'solid', borderTopColor: '#415a77'
  },
  'pg-btn': {
    width: '92px', height: '30px',
    backgroundColor: '#415a77', borderRadius: '6px',
    marginLeft: '8px', marginRight: '8px',
    display: 'flex', alignItems: 'center', justifyContent: 'center'
  },
  'pg-btn-off': { backgroundColor: '#2a3a52' },
  'pg-btn-text': { fontSize: '15px', color: '#e0e1dd', textAlign: 'center' },
  'pg-info': {
    flex: 1, fontSize: '14px', color: '#778da3', textAlign: 'center'
  }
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
      // 必须用 IIFE 捕获当前书签：var 声明的 i 被所有回调共享，
      // 循环结束后 i === length，点击时 _vm.bookmarks[i] 为 undefined。
      items.push((function (bm) {
        var onTap = function () { _vm.open(bm); };
        return _c('div', {
          staticClass: ['bm-item'],
          on: { click: onTap }
        }, [
          _c('div', {
            staticClass: ['bm-badge'],
            on: { click: onTap }
          }, [_c('text', {
            staticClass: ['bm-badge-text'],
            on: { click: onTap }
          }, [_vm._v(_vm._s(bm.label))])]),
          _c('div', { staticClass: ['bm-info'], on: { click: onTap } }, [
            _c('text', { staticClass: ['bm-name'], on: { click: onTap } }, [_vm._v(_vm._s(bm.name))]),
            _c('text', { staticClass: ['bm-url'], on: { click: onTap } }, [_vm._v(_vm._s(bm.url))])
          ])
        ]);
      })(_vm.bookmarks[i]));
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
    var pager = _c('div', { staticClass: ['pager'] }, [
      _c('div', {
        staticClass: _vm.hasPrev ? ['pg-btn'] : ['pg-btn', 'pg-btn-off'],
        on: { click: _vm.prevPage }
      }, [_c('text', {
        staticClass: ['pg-btn-text'],
        on: { click: _vm.prevPage }
      }, [_vm._v('上一页')])]),
      _c('text', { staticClass: ['pg-info'] }, [
        _vm._v(_vm._s(_vm.pageIndex + 1) + ' / ' + _vm._s(_vm.totalPages))
      ]),
      _c('div', {
        staticClass: _vm.hasNext ? ['pg-btn'] : ['pg-btn', 'pg-btn-off'],
        on: { click: _vm.nextPage }
      }, [_c('text', {
        staticClass: ['pg-btn-text'],
        on: { click: _vm.nextPage }
      }, [_vm._v('下一页')])])
    ]);

    body = _c('div', { staticClass: ['content'] }, [
      _c('text', { staticClass: ['page-title'] }, [_vm._v(_vm._s(_vm.pageTitle || '网页'))]),
      _c('div', { staticClass: ['page-body'] }, [
        _c('text', { staticClass: ['page-text'] }, [_vm._v(_vm._s(_vm.pageContent))])
      ]),
      pager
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
