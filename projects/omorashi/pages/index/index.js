// ===== omorashi.org 词典笔客户端 - 单页应用（模块化一次到位）=====
// 约定：只用 console.warn 调试（只有 warn 落盘）；不用箭头函数/模板串；
// 点击不冒泡，容器与 text 子元素都要绑 click。
// bridge 是「模块」不是全局（globalThis.bridge === undefined），必须 import。
// 缺这一行会导致 shell() 恒 null、sizeOf() 恒 0，保存链路全废。
import bridge from 'bridge';

// 单页模块内联 BasePage（模块间不共享作用域，app.js 里的 BasePage 此处不可见）
class PageRes extends $falcon.Page {
  constructor() { super(); this.falconOnTokens = []; }
  on(n, c) { var t = $falcon.on(n, c); this.falconOnTokens.push([t, n]); return t; }
  off(n, c) { $falcon.off(n, c); }
  release() { this.falconOnTokens = []; }
}
class BasePage extends PageRes {
  constructor() { super(); }
  onLoad(options) {}
  onShow() {}
  onHide() {}
  onUnload() { this.release(); }
  beforeVueInstantiate() {}
}

var DEFAULT_RELAY = 'http://192.168.101.31:3080';
var TIMEOUT_MS = 20000;
var FS_PIC = '/userdisk/Favorite/Pictures';
var FS_VIDEO = '/userdisk/Favorite/Videos';

// ---------- 小工具 ----------
// 设备文本渲染器遇到非 BMP 字符（emoji / 国旗，UTF-16 代理对）会渲染线程卡死→ANR，
// 统一在显示前剔除代理对与零宽字符。
function cleanText(s) {
  var out = '', i, c;
  for (i = 0; i < s.length; i++) {
    c = s.charCodeAt(i);
    // 非 BMP 代理对（emoji）与零宽/方向控制
    if (c >= 0xD800 && c <= 0xDFFF) continue;
    if (c === 0xFEFF || (c >= 0x200B && c <= 0x200F) || c === 0x2028 || c === 0x2029) continue;
    // 变体选择符 + 符号/表情区（⭐ U+2B50、✨ U+2728、❤ U+2764 等）会让渲染线程卡死
    if (c >= 0xFE00 && c <= 0xFE0F) continue;
    if (c >= 0x2300 && c <= 0x23FF) continue;
    if (c >= 0x2600 && c <= 0x27BF) continue;
    if (c >= 0x2B00 && c <= 0x2BFF) continue;
    out += s.charAt(i);
  }
  return out;
}

function safeStr(v) {
  if (v === null || v === undefined) return '';
  if (typeof v === 'string') return cleanText(v);
  if (typeof v === 'number' || typeof v === 'boolean') return '' + v;
  return '';
}

function describeVal(v) {
  try {
    if (v === null) return 'null';
    if (v === undefined) return 'undef';
    var t = typeof v;
    if (t === 'object') {
      var keys = [];
      for (var k in v) { keys.push(k); if (keys.length > 12) break; }
      return 'obj{' + keys.join(',') + '}';
    }
    return t + ':' + ('' + v).slice(0, 60);
  } catch (e) { return 'unprintable'; }
}

// 层层剥壳取字符串（relay 返回可能是 {result: "json"} 等）
function unwrapHttp(r) {
  var keys = ['result', 'data', 'body', 'text', 'content'];
  var cur = r;
  for (var i = 0; i < 4; i++) {
    if (cur === null || cur === undefined) return '';
    if (typeof cur === 'string') return cur;
    if (typeof cur === 'object') {
      var hit = null;
      for (var j = 0; j < keys.length; j++) {
        var v = cur[keys[j]];
        if (v !== null && v !== undefined && (typeof v === 'string' || typeof v === 'object')) {
          hit = v; break;
        }
      }
      if (hit === null) return '';
      cur = hit;
    } else {
      return '' + cur;
    }
  }
  return typeof cur === 'string' ? cur : '';
}

// 从 downloadFile 返回值里找落盘路径（层级剥，绝不 JSON.stringify 原生对象）
function cachePathOf(v) {
  var keys = ['path', 'filePath', 'savePath', 'file', 'result', 'data', 'url'];
  var cur = v;
  for (var i = 0; i < 6; i++) {
    if (cur === null || cur === undefined) return '';
    if (typeof cur === 'string') return cur;
    if (typeof cur === 'object') {
      var hit = null;
      for (var j = 0; j < keys.length; j++) {
        if (cur[keys[j]] !== null && cur[keys[j]] !== undefined) { hit = cur[keys[j]]; break; }
      }
      if (hit === null) return '';
      cur = hit;
    } else return '' + cur;
  }
  return typeof cur === 'string' ? cur : '';
}

function shortText(s, n) {
  s = safeStr(s).replace(/\s+/g, ' ').replace(/^\s+|\s+$/g, '');
  if (s.length <= n) return s;
  return s.slice(0, n) + '…';
}

// ---------- 样式 ----------
var W = '1020px';
var style_0 = { '_': {
  root: { width: W, height: '100%', backgroundColor: '#101014', display: 'flex',
          flexDirection: 'column', fontSize: '13px' },

  topbar: { width: W, height: '52px', backgroundColor: '#17171c', display: 'flex',
            flexDirection: 'row', alignItems: 'center', paddingLeft: '14px',
            paddingRight: '14px', borderBottomWidth: '1px', borderBottomColor: '#26262e',
            borderBottomStyle: 'solid' },
  topTitle: { flex: 1, fontSize: '19px', color: '#f2f2f5', fontWeight: 'bold' },
  topBtn: { height: '34px', paddingLeft: '14px', paddingRight: '14px', marginLeft: '8px',
            backgroundColor: '#26262e', display: 'flex', alignItems: 'center',
            justifyContent: 'center' },
  topBtnText: { fontSize: '13px', color: '#c8c8d2' },
  topBtnOn: { height: '34px', paddingLeft: '14px', paddingRight: '14px', marginLeft: '8px',
              backgroundColor: '#5a8dee', display: 'flex', alignItems: 'center',
              justifyContent: 'center' },
  topBtnTextOn: { fontSize: '13px', color: '#ffffff', fontWeight: 'bold' },

  banner: { width: W, minHeight: '36px', paddingLeft: '14px', paddingRight: '14px',
            paddingTop: '8px', paddingBottom: '8px', backgroundColor: '#3a2a12',
            display: 'flex', flexDirection: 'row', alignItems: 'center' },
  bannerText: { flex: 1, fontSize: '13px', color: '#ffd08a' },
  bannerErr: { backgroundColor: '#3d1a1a' },
  bannerTextErr: { flex: 1, fontSize: '13px', color: '#ff9b9b' },
  toastBar: { width: W, height: '34px', backgroundColor: '#1d2b1d', display: 'flex',
              alignItems: 'center', paddingLeft: '14px', paddingRight: '14px' },
  toastText: { flex: 1, fontSize: '12px', color: '#9fe09f' },

  body: { width: W, flex: 1, display: 'flex', flexDirection: 'column',
          overflow: 'hidden' },
  // scroller 不吃 flex:1，必须给明确高度（100% 跟随 body 的 flex 高度）
  scroll: { width: W, height: '100%' },
  scrollInner: { width: '100%', display: 'flex', flexDirection: 'column',
                 paddingLeft: '10px', paddingRight: '10px', paddingTop: '8px' },

  secHead: { width: '100%', fontSize: '12px', color: '#7d7d8c', marginTop: '10px',
             marginBottom: '6px', letterSpacing: '1px' },
  card: { width: '100%', backgroundColor: '#1b1b22', marginBottom: '8px',
          paddingLeft: '12px', paddingRight: '12px', paddingTop: '10px',
          paddingBottom: '10px', display: 'flex', flexDirection: 'column',
          borderRadius: '6px' },
  cardTitle: { fontSize: '16px', color: '#e9e9f0', fontWeight: 'bold' },
  cardDesc: { fontSize: '11px', color: '#8a8a99', marginTop: '4px' },
  cardMeta: { fontSize: '11px', color: '#6e6e7d', marginTop: '6px' },

  row: { width: '100%', backgroundColor: '#1b1b22', marginBottom: '6px',
         paddingLeft: '12px', paddingRight: '12px', paddingTop: '9px',
         paddingBottom: '9px', display: 'flex', flexDirection: 'column',
         borderRadius: '5px' },
  rowTitle: { fontSize: '14px', color: '#e4e4ec' },
  rowMeta: { fontSize: '11px', color: '#70707f', marginTop: '5px' },
  tagPin: { fontSize: '10px', color: '#ffcf6b', marginRight: '5px' },
  tagLock: { fontSize: '10px', color: '#ff8d8d', marginRight: '5px' },

  pager: { width: W, height: '46px', backgroundColor: '#17171c', display: 'flex',
           flexDirection: 'row', alignItems: 'center', justifyContent: 'center',
           borderTopWidth: '1px', borderTopColor: '#26262e', borderTopStyle: 'solid' },
  pagerBtn: { height: '32px', paddingLeft: '18px', paddingRight: '18px',
              backgroundColor: '#26262e', display: 'flex', alignItems: 'center',
              justifyContent: 'center', marginLeft: '6px', marginRight: '6px' },
  pagerBtnOff: { backgroundColor: '#1b1b21' },
  pagerText: { fontSize: '13px', color: '#c8c8d2' },
  pagerTextOff: { fontSize: '13px', color: '#4a4a55' },
  pagerLabel: { fontSize: '13px', color: '#8a8a99', marginLeft: '10px', marginRight: '10px' },

  post: { width: '100%', backgroundColor: '#1b1b22', marginBottom: '8px',
          paddingLeft: '12px', paddingRight: '12px', paddingTop: '10px',
          paddingBottom: '10px', display: 'flex', flexDirection: 'column',
          borderRadius: '6px' },
  postHead: { width: '100%', display: 'flex', flexDirection: 'row',
              alignItems: 'center', marginBottom: '6px' },
  postAuthor: { fontSize: '13px', color: '#9ec1ff', fontWeight: 'bold', flex: 1 },
  postGroup: { fontSize: '10px', color: '#6e6e7d', marginRight: '8px' },
  postTime: { fontSize: '11px', color: '#6e6e7d' },
  postPara: { width: '100%', fontSize: '13px', color: '#d6d6e0', marginTop: '5px',
              lineHeight: '20px' },
  quote: { width: '100%', backgroundColor: '#23232b', marginTop: '6px',
           paddingLeft: '8px', paddingRight: '8px', paddingTop: '6px',
           paddingBottom: '6px', borderLeftWidth: '3px', borderLeftColor: '#5a8dee',
           borderLeftStyle: 'solid' },
  quoteText: { fontSize: '12px', color: '#9a9aa8' },
  mediaHead: { width: '100%', fontSize: '11px', color: '#7d7d8c', marginTop: '8px' },

  thumbWrap: { width: '100%', display: 'flex', flexDirection: 'row',
               flexWrap: 'wrap', marginTop: '6px' },
  thumb: { width: '150px', height: '150px', marginRight: '6px', marginBottom: '6px',
           backgroundColor: '#26262e', borderRadius: '4px' },
  thumbHint: { fontSize: '10px', color: '#6e6e7d', marginTop: '2px' },

  vidRow: { width: '100%', backgroundColor: '#23232b', marginTop: '6px',
            paddingLeft: '10px', paddingRight: '10px', paddingTop: '8px',
            paddingBottom: '8px', display: 'flex', flexDirection: 'row',
            alignItems: 'center', borderRadius: '4px' },
  vidIcon: { fontSize: '14px', color: '#5a8dee', marginRight: '8px' },
  vidName: { flex: 1, fontSize: '12px', color: '#d6d6e0' },
  vidSize: { fontSize: '11px', color: '#6e6e7d' },

  // viewer
  fsRoot: { width: W, height: '100%', backgroundColor: '#000000', display: 'flex',
            flexDirection: 'column' },
  fsBar: { width: W, height: '48px', backgroundColor: '#0a0a0a', display: 'flex',
           flexDirection: 'row', alignItems: 'center', paddingLeft: '10px',
           paddingRight: '10px' },
  fsLabel: { flex: 1, fontSize: '13px', color: '#c8c8d2' },
  fsStage: { width: W, flex: 1, overflow: 'hidden', display: 'flex',
             alignItems: 'center', justifyContent: 'center' },
  // 缩放容器必须有明确尺寸且居中，transform-origin:center 才有意义（randompic:fsCanvas）
  fsCanvas: { width: W, height: '100%', display: 'flex',
              alignItems: 'center', justifyContent: 'center' },
  fsImg: { width: '100%', height: '100%' },
  fsFoot: { width: W, height: '52px', backgroundColor: '#0a0a0a', display: 'flex',
            flexDirection: 'row', alignItems: 'center', justifyContent: 'center' },
  fsZoomLabel: { fontSize: '13px', color: '#c8c8d2', marginLeft: '12px',
                 marginRight: '12px' },

  // settings / probe
  fieldLabel: { fontSize: '12px', color: '#8a8a99', marginTop: '10px' },
  input: { width: '100%', height: '40px', backgroundColor: '#26262e', marginTop: '4px',
           paddingLeft: '12px', paddingRight: '12px', display: 'flex', alignItems: 'center' },
  inputValue: { fontSize: '13px', color: '#e4e4ec' },
  btn: { height: '40px', paddingLeft: '16px', paddingRight: '16px',
         backgroundColor: '#5a8dee', display: 'flex', alignItems: 'center',
         justifyContent: 'center', marginTop: '10px', borderRadius: '4px' },
  btnText: { fontSize: '13px', color: '#ffffff', fontWeight: 'bold' },
  btnGray: { backgroundColor: '#26262e' },
  btnTextGray: { fontSize: '13px', color: '#c8c8d2' },
  logLine: { width: '100%', fontSize: '11px', color: '#9a9aa8', marginTop: '4px',
             lineHeight: '16px' },

  empty: { width: '100%', fontSize: '13px', color: '#6e6e7d', marginTop: '30px' },
  loading: { width: '100%', fontSize: '13px', color: '#5a8dee', marginTop: '30px' }
} };

// ---------- 组件脚本 ----------
var script = {
  name: 'omorashi',

  data: function () {
    return {
      view: 'home',
      stack: [],
      busy: false,
      errText: '',

      relay: DEFAULT_RELAY,
      health: null,
      healthText: '未检测',
      loggedIn: false,
      user: '',

      sections: [],
      forum: { id: 0, title: '', slug: '', page: 1, pages: 1, topics: [] },
      topic: { id: 0, title: '', page: 1, pages: 1, posts: [] },

      viewer: { list: [], idx: 0, zoom: 1, x: 0, y: 0, drag: null, key: 0 },
      probeLog: [],
      probeBusy: false,

      settingsRelay: '',
      loginUser: '',
      loginPass: '',
      searchKey: '',
      search: { key: '', page: 1, pages: 1, count: 0, results: [] },
      player: { video: null, text: '', playing: false },
      toast: ''
    };
  },

  mounted: function () {
    console.warn('[OM] mounted');
    var self = this;
    try {
      if ($falcon.jsapi && $falcon.jsapi.storage) {
        var r = $falcon.jsapi.storage.getStorage({ key: 'omor_relay' });
        var v = safeStr(r && r.result !== undefined ? r.result : r);
        if (v && v.indexOf('http') === 0) { this.relay = v; }
      }
    } catch (e) { console.warn('[OM] storage read fail: ' + e); }
    this.settingsRelay = this.relay;
    this.ping();
    this.loadForums();
  },

  methods: {
    // ---------- 基础 ----------
    shell: function (cmd) {
      try {
        if (typeof bridge === 'undefined' || !bridge || !bridge.Shell) return null;
        var r = bridge.Shell.exec(cmd);
        if (r && typeof r === 'object') return '' + (r.output || '');
        return '' + (r || '');
      } catch (e) {
        console.warn('[OM] shell err: ' + e);
        return null;
      }
    },

    sizeOf: function (path) {
      var chk = this.shell('test -f "' + path + '" && wc -c < "' + path + '" || echo NOFILE');
      var n = parseInt(('' + (chk || '')).replace(/[^0-9]/g, '').slice(0, 12), 10);
      return isNaN(n) ? 0 : n;
    },

    enc: function (u) { return encodeURIComponent(safeStr(u)); },

    // 设备 downloadFile 会丢掉 URL 的 query（实测，见 docs/笔上DSH-miniapp分析.md），
    // 所以给设备的下载地址必须把参数编进路径：/f/img/<hex>、/f/media/<hex>。
    // 纯 ES5 实现（设备无 Buffer / TextEncoder）。
    encHex: function (u) {
      var s = unescape(encodeURIComponent(safeStr(u)));
      var out = '';
      for (var i = 0; i < s.length; i++) {
        var h = s.charCodeAt(i).toString(16);
        out += h.length < 2 ? '0' + h : h;
      }
      return out;
    },

    // ---------- 输入法（照 randompic 的 IME 路径，设备的 input 标签不可用） ----------
    gmFromModule: function (m) {
      if (!m) return null;
      var G = m.default || m;
      var cands = [G, m];
      for (var i = 0; i < cands.length; i++) {
        var c = cands[i];
        if (!c) continue;
        try {
          if (c.Global && typeof c.Global === 'function') {
            var inst = new c.Global();
            if (inst && typeof inst.startTextEdit === 'function') return inst;
          }
        } catch (e1) {}
        if (typeof c.startTextEdit === 'function') return c;
      }
      return null;
    },

    getGMSync: function () {
      try {
        var m = null;
        try { m = require('global'); } catch (e1) { m = null; }
        var gm = this.gmFromModule(m);
        if (gm) return gm;
      } catch (e2) {}
      try {
        if (typeof globalModule !== 'undefined' && globalModule) {
          var g1 = this.gmFromModule(globalModule);
          if (g1) return g1;
        }
      } catch (e3) {}
      try {
        if (typeof globalThis !== 'undefined' && globalThis) {
          var g2 = this.gmFromModule(globalThis);
          if (g2) return g2;
        }
      } catch (e4) {}
      return null;
    },

    ensureGM: function (cb) {
      var self = this;
      if (this._gm) { try { cb(this._gm); } catch (e0) {} return; }
      if (this._gmWaiters) { this._gmWaiters.push(cb); return; }
      this._gmWaiters = [cb];

      var settled = false;
      var finish = function (gm) {
        if (settled) return;
        settled = true;
        if (gm) self._gm = gm;
        var ws = self._gmWaiters || [];
        self._gmWaiters = null;
        for (var i = 0; i < ws.length; i++) {
          try { ws[i](gm || null); } catch (e1) {}
        }
      };

      var sync = this.getGMSync();
      if (sync) { finish(sync); return; }

      var timer = null;
      try {
        timer = setTimeout(function () {
          timer = null;
          finish(self.getGMSync());
        }, 1800);
      } catch (e2) {}

      var clearT = function () { if (timer) { clearTimeout(timer); timer = null; } };

      try {
        var p = import('global');
        if (p && typeof p.then === 'function') {
          p.then(function (m) {
            clearT();
            finish(self.gmFromModule(m) || self.getGMSync());
          })['catch'](function () {
            clearT();
            finish(self.getGMSync());
          });
        } else {
          clearT();
          finish(this.gmFromModule(p) || this.getGMSync());
        }
      } catch (e4) {
        clearT();
        finish(this.getGMSync());
      }
    },

    imeRegister: function (gmIn) {
      var self = this;
      if (this._imeOn) return this._imeOn;
      var gm = gmIn || this._gm || this.getGMSync();
      if (!gm || typeof gm.textEditFinished === 'undefined' || !gm.textEditFinished) return null;
      this._imeOn = function (uuid, jsonData) {
        try {
          if (uuid !== self._imeUuid || !self.editingKey) return;
          var res = {};
          try { res = JSON.parse(jsonData) || {}; } catch (e0) { res = {}; }
          var gm2 = self._gm || self.getGMSync();
          if (gm2 && typeof gm2.closeTextEdit === 'function') gm2.closeTextEdit(uuid);
          self._imeUuid = null;
          var key = self.editingKey;
          self.editingKey = '';
          if (!res.editConfirmed) return;
          var text = (res.text === undefined || res.text === null) ? '' : ('' + res.text);
          if (key === 'relay') { self.settingsRelay = text; self.saveRelay(); }
          else if (key === 'user') { self.loginUser = text; }
          else if (key === 'pass') { self.loginPass = text; }
          else if (key === 'search') { self.searchKey = text; self.doSearch(); }
          console.warn('[OM] ime ok ' + key + '=' + text);
        } catch (e) { console.warn('[OM] ime cb err ' + e); }
      };
      try { gm.textEditFinished.on(this._imeOn); } catch (e) {
        this._imeOn = null;
        return null;
      }
      return this._imeOn;
    },

    editFieldLegacy: function (k, cur) {
      try {
        if (this.$npage && this.$npage.startTextEdit) {
          this.editingKey = k;
          this.$npage.startTextEdit({ text: cur, inputType: 'ZhCnPreferred', enterButtonText: '确定' });
          return true;
        }
      } catch (e) {}
      this.errText = '本机无法调起系统输入法';
      return false;
    },

    // 点击输入框 -> 调起系统输入法，结果回填到对应字段
    editField: function (k) {
      var self = this;
      var cur = k === 'relay' ? safeStr(this.settingsRelay)
        : k === 'user' ? safeStr(this.loginUser)
          : k === 'pass' ? safeStr(this.loginPass) : safeStr(this.searchKey);
      this.ensureGM(function (gm) {
        if (gm && typeof gm.startTextEdit === 'function') {
          if (!self.imeRegister(gm)) { self.editFieldLegacy(k, cur); return; }
          try {
            self.editingKey = k;
            self._imeUuid = gm.startTextEdit(JSON.stringify({
              text: cur,
              placeholder: k === 'pass' ? '密码' : (k === 'relay' ? 'http://ip:3080' : '请输入'),
              autofocus: true,
              maxlength: 200,
              showCursor: true,
              inputType: 'ZhCNPreferred',
              multiLinesEditVisible: false,
              enterButtonText: '确认'
            }));
            if (self._imeUuid) return;
            self.editingKey = '';
          } catch (e) {
            self.editingKey = '';
          }
        }
        self.editFieldLegacy(k, cur);
      });
    },

    // 统一 HTTP GET -> JSON 对象；失败返回 null 并写 errText
    apiGet: function (path, cb) {
      var self = this;
      var url = this.relay + path;
      var fn = null, owner = null;
      var api = $falcon.jsapi;
      if (api.http && typeof api.http.request === 'function') { fn = api.http.request; owner = api.http; }
      else if (api['http.request'] && typeof api['http.request'] === 'function') { fn = api['http.request']; owner = api; }
      if (!fn) { self.errText = '设备无 http.request'; console.warn('[OM] no http.request'); if (cb) cb(null); return; }

      var done = false;
      var timer = setTimeout(function () {
        if (done) return;
        done = true;
        console.warn('[OM] TIMEOUT ' + path);
        self.busy = false;
        self.errText = '请求超时：' + path;
        if (cb) cb(null);
      }, TIMEOUT_MS + 5000);

      var settle = function (raw) {
        if (done) return;
        done = true;
        clearTimeout(timer);
        var txt = unwrapHttp(raw);
        if (!txt) {
          console.warn('[OM] empty body ' + path + ' raw=' + describeVal(raw));
          self.errText = '中转返回空：' + path;
          if (cb) cb(null);
          return;
        }
        var obj = null;
        try { obj = JSON.parse(txt); } catch (e) {
          console.warn('[OM] bad json ' + path + ': ' + ('' + txt).slice(0, 120));
          self.errText = '中转返回非 JSON';
          if (cb) cb(null);
          return;
        }
        if (obj && obj.ok === false) {
          self.errText = '中转错误：' + safeStr(obj.message || obj.detail || obj.error || 'unknown');
          console.warn('[OM] relay err ' + path + ' ' + self.errText);
          if (cb) cb(null);
          return;
        }
        self.errText = '';
        if (cb) cb(obj);
      };

      try {
        var ret = fn.call(owner, { url: url, method: 'GET', timeout: TIMEOUT_MS });
        if (ret && typeof ret.then === 'function') ret.then(settle, function (e) {
          console.warn('[OM] http reject ' + path + ': ' + e);
          if (!done) { done = true; clearTimeout(timer); self.errText = '网络失败'; if (cb) cb(null); }
        });
        else settle(ret);
      } catch (e) {
        console.warn('[OM] http throw ' + path + ': ' + e);
        if (!done) { done = true; clearTimeout(timer); self.errText = '网络异常'; if (cb) cb(null); }
      }
    },

    apiPost: function (path, body, cb) {
      var self = this;
      var url = this.relay + path;
      var api = $falcon.jsapi;
      var fn = null, owner = null;
      if (api.http && typeof api.http.request === 'function') { fn = api.http.request; owner = api.http; }
      else if (api['http.request'] && typeof api['http.request'] === 'function') { fn = api['http.request']; owner = api; }
      if (!fn) { self.errText = '设备无 http.request'; if (cb) cb(null); return; }
      var done = false;
      var timer = setTimeout(function () {
        if (done) return;
        done = true;
        console.warn('[OM] POST TIMEOUT ' + path);
        self.errText = '请求超时：' + path;
        if (cb) cb(null);
      }, TIMEOUT_MS + 5000);
      var settle = function (raw) {
        if (done) return;
        done = true;
        clearTimeout(timer);
        var txt = unwrapHttp(raw);
        var obj = null;
        try { obj = txt ? JSON.parse(txt) : null; } catch (e) { obj = null; }
        if (!obj) {
          console.warn('[OM] post bad body ' + path + ' raw=' + describeVal(raw));
          self.errText = '中转返回不可解析';
          if (cb) cb(null);
          return;
        }
        if (cb) cb(obj);
      };
      try {
        var ret = fn.call(owner, {
          url: url, method: 'POST', timeout: TIMEOUT_MS,
          headers: { 'Content-Type': 'application/json' },
          data: JSON.stringify(body)
        });
        if (ret && typeof ret.then === 'function') {
          ret.then(settle, function (e) {
            if (done) return;
            done = true;
            clearTimeout(timer);
            console.warn('[OM] post reject ' + path + ': ' + e);
            self.errText = '网络失败';
            if (cb) cb(null);
          });
        } else settle(ret);
      } catch (e) {
        if (!done) { done = true; clearTimeout(timer); }
        console.warn('[OM] post throw: ' + e);
        if (cb) cb(null);
      }
    },

    // ---------- 视图 ----------
    pushView: function (v) {
      this.stack.push(this.view);
      this.view = v;
    },
    goBack: function () {
      if (this.stack.length) this.view = this.stack.pop();
      else this.view = 'home';
      if (this.view === 'home') this.loadForums();
    },
    goHome: function () {
      this.stack = [];
      this.view = 'home';
      this.loadForums();
    },

    // ---------- 首页 ----------
    ping: function () {
      var self = this;
      this.apiGet('/api/health', function (o) {
        if (!o) { self.healthText = '中转未连接'; return; }
        self.health = o;
        self.loggedIn = !!o.loggedIn;
        self.user = safeStr(o.user);
        self.healthText = '中转正常' + (o.cfOk ? ' · CF 有效' : ' · CF 失效') +
          (o.loggedIn ? ' · 已登录 ' + self.user : ' · 未登录');
        console.warn('[OM] health ' + self.healthText);
      });
    },

    loadForums: function () {
      var self = this;
      // 不因别的请求在跑就丢弃本次加载：旧实现 this.busy 卡死后首页/板块会静默不刷新
      var seq = (this._forumsSeq || 0) + 1;
      this._forumsSeq = seq;
      this.busy = true;
      this.apiGet('/api/forums', function (o) {
        if (self._forumsSeq !== seq) return;
        self.busy = false;
        if (!o) return;
        self.sections = o.sections || [];
        console.warn('[OM] forums sections=' + self.sections.length);
      });
    },

    openForum: function (id, title, slug) {
      var self = this;
      this.forum = { id: id, title: title, slug: slug || '', page: 1, pages: 1, topics: [] };
      this.pushView('forum');
      this.loadForum(1);
    },

    loadForum: function (page) {
      var self = this;
      var seq = (this._forumSeq || 0) + 1;
      this._forumSeq = seq;
      this.busy = true;
      var p = page < 1 ? 1 : page;
      var slug = safeStr(this.forum.slug);
      var path = '/api/forum?id=' + this.forum.id + '&page=' + p + (slug ? '&slug=' + this.enc(slug) : '');
      this.apiGet(path, function (o) {
        if (self._forumSeq !== seq) return;
        self.busy = false;
        if (!o) return;
        self.forum = {
          id: o.forumId || self.forum.id,
          title: safeStr(o.title) || self.forum.title,
          slug: self.forum.slug || '',
          page: o.page || p,
          pages: o.pages || 1,
          topics: o.topics || []
        };
        console.warn('[OM] forum ' + self.forum.id + ' p' + self.forum.page + '/' + self.forum.pages +
          ' n=' + self.forum.topics.length);
      });
    },

    openTopic: function (id) {
      var self = this;
      this.topic = { id: id, title: '', page: 1, pages: 1, posts: [] };
      this.pushView('topic');
      this.loadTopic(1);
    },

    loadTopic: function (page) {
      var self = this;
      var seq = (this._topicSeq || 0) + 1;
      this._topicSeq = seq;
      this.busy = true;
      var p = page < 1 ? 1 : page;
      this.apiGet('/api/topic?id=' + this.topic.id + '&page=' + p, function (o) {
        if (self._topicSeq !== seq) return;
        self.busy = false;
        if (!o) return;
        self.topic = {
          id: self.topic.id,
          title: safeStr(o.title),
          page: o.page || p,
          pages: o.pages || 1,
          posts: o.posts || []
        };
        console.warn('[OM] topic ' + self.topic.id + ' posts=' + self.topic.posts.length);
      });
    },

    // ---------- 图片 / 视频 ----------
    collectImages: function (post) {
      var out = [];
      var imgs = post.images || [];
      for (var i = 0; i < imgs.length; i++) {
        var it = imgs[i];
        out.push({
          thumb: self_abs(it.thumb || it.full),
          full: self_abs(it.full || it.thumb)
        });
      }
      return out;
    },

    openViewer: function (list, idx) {
      this.viewer = { list: list, idx: idx, zoom: 1, x: 0, y: 0, drag: null, key: this.viewer.key + 1 };
      this.pushView('viewer');
      console.warn('[OM] viewer idx=' + idx + ' n=' + list.length);
    },

    viewerSrc: function () {
      var it = this.viewer.list[this.viewer.idx];
      if (!it) return '';
      var u = it.full || it.thumb;
      return this.relay + '/api/img?u=' + this.enc(u);
    },

    viewerNext: function () {
      if (this.viewer.idx + 1 < this.viewer.list.length) {
        this.viewer.idx = this.viewer.idx + 1;
        this.viewer.zoom = 1; this.viewer.x = 0; this.viewer.y = 0;
        this.viewer.key = this.viewer.key + 1;
      }
    },
    viewerPrev: function () {
      if (this.viewer.idx > 0) {
        this.viewer.idx = this.viewer.idx - 1;
        this.viewer.zoom = 1; this.viewer.x = 0; this.viewer.y = 0;
        this.viewer.key = this.viewer.key + 1;
      }
    },
    zoomIn: function () {
      this.viewer.zoom = Math.min(8, Math.round((this.viewer.zoom + 0.5) * 10) / 10);
      this.clampViewer();
    },
    zoomOut: function () {
      this.viewer.zoom = Math.max(1, Math.round((this.viewer.zoom - 0.5) * 10) / 10);
      this.clampViewer();
    },
    zoomReset: function () { this.viewer.zoom = 1; this.viewer.x = 0; this.viewer.y = 0; },

    // 放大后限制平移范围，避免图片被拖出屏幕再也找不回来
    clampViewer: function () {
      var v = this.viewer;
      if (v.zoom <= 1) { v.x = 0; v.y = 0; return; }
      var maxX = Math.round(1020 * (v.zoom - 1) / 2);
      var maxY = Math.round(560 * (v.zoom - 1) / 2);
      if (v.x > maxX) v.x = maxX; if (v.x < -maxX) v.x = -maxX;
      if (v.y > maxY) v.y = maxY; if (v.y < -maxY) v.y = -maxY;
    },

    onViewerTouchStart: function (e) {
      var ts = e && e.touches ? e.touches : [];
      if (ts.length >= 2) {
        var dx = ts[0].x - ts[1].x, dy = ts[0].y - ts[1].y;
        this.viewer.drag = { mode: 'pinch', dist: Math.sqrt(dx * dx + dy * dy) || 1,
                             scale: this.viewer.zoom };
      } else if (ts.length === 1) {
        this.viewer.drag = { mode: 'pan', sx: ts[0].x, sy: ts[0].y,
                             ox: this.viewer.x, oy: this.viewer.y };
      }
    },
    onViewerTouchMove: function (e) {
      var d = this.viewer.drag;
      if (!d) return;
      var ts = e && e.touches ? e.touches : [];
      if (d.mode === 'pinch' && ts.length >= 2) {
        var dx = ts[0].x - ts[1].x, dy = ts[0].y - ts[1].y;
        var dist = Math.sqrt(dx * dx + dy * dy) || 1;
        var z = d.scale * (dist / d.dist);
        if (z < 1) z = 1; if (z > 8) z = 8;
        this.viewer.zoom = Math.round(z * 10) / 10;
      } else if (d.mode === 'pan' && ts.length === 1) {
        this.viewer.x = d.ox + (ts[0].x - d.sx);
        this.viewer.y = d.oy + (ts[0].y - d.sy);
      }
    },
    onViewerTouchEnd: function () { this.viewer.drag = null; this.clampViewer(); },

    openPlayer: function (v) { this.playVideo(v); },

    // toast 自动消失：token 防「新提示被旧定时器清掉」
    setToast: function (msg, ms) {
      var self = this;
      this.toast = safeStr(msg);
      this.toastSeq = (this.toastSeq || 0) + 1;
      var tok = this.toastSeq;
      this.toastToken = tok;
      console.warn('[OM] toast ' + this.toast);
      try {
        setTimeout(function () {
          if (self.toastToken === tok) self.toast = '';
        }, ms || 2600);
      } catch (e) { /* 无 setTimeout 则常驻，不影响功能 */ }
    },

    // ---------- 设置 / 探针 ----------
    saveRelay: function () {
      var v = safeStr(this.settingsRelay).replace(/\/+$/, '');
      if (v.indexOf('http') !== 0) { this.errText = '地址必须以 http 开头'; return; }
      this.relay = v;
      try {
        $falcon.jsapi.storage.setStorage({ key: 'omor_relay', value: v });
      } catch (e) { console.warn('[OM] storage write fail: ' + e); }
      this.ping();
      this.loadForums();
      console.warn('[OM] relay set ' + v);
    },

    doLogin: function () {
      var self = this;
      var u = safeStr(this.loginUser), p = safeStr(this.loginPass);
      if (!u || !p) { this.errText = '用户名和密码都要填'; return; }
      this.busy = true;
      // 设备 http.request POST 实测不带 body，登录走 GET query
      this.apiGet('/api/login?auth=' + this.enc(u) + '&password=' + this.enc(p), function (o) {
        self.busy = false;
        if (!o) {
          if (self.errText && self.errText.indexOf('中转错误：') === 0) {
            self.errText = '登录失败：' + self.errText.slice(5);
          } else if (!self.errText) {
            self.errText = '登录无响应';
          }
          return;
        }
        self.loggedIn = !!o.loggedIn;
        self.user = safeStr(o.user);
        if (!o.loggedIn) { self.errText = '登录失败：' + safeStr(o.detail || o.message || o.error || '账号或密码错'); return; }
        self.errText = '';
        self.loginPass = '';
        self.ping();
        console.warn('[OM] login ok ' + self.user);
      });
    },

    doLogout: function () {
      var self = this;
      this.apiGet('/api/logout', function (o) {
        if (!o) return;
        self.loggedIn = !!o.loggedIn;
        self.user = safeStr(o.user);
        self.ping();
      });
    },

    // ---------- 搜索 ----------
    openSearch: function () {
      this.search = { key: this.searchKey, page: 1, pages: 1, count: 0, results: [] };
      this.pushView('search');
      if (this.searchKey) this.doSearch();
    },

    doSearch: function () {
      var self = this;
      var q = safeStr(this.searchKey).replace(/^\s+|\s+$/g, '');
      if (!q) { this.errText = '请输入搜索关键词'; return; }
      var seq = (this._searchSeq || 0) + 1;
      this._searchSeq = seq;
      this.busy = true;
      var p = this.search.page < 1 ? 1 : this.search.page;
      this.apiGet('/api/search?q=' + this.enc(q) + '&type=forums_topic&page=' + p, function (o) {
        if (self._searchSeq !== seq) return;
        self.busy = false;
        if (!o) return;
        self.search = {
          key: q,
          page: o.page || p,
          pages: o.pages || 1,
          count: o.count || (o.results ? o.results.length : 0),
          results: o.results || []
        };
        if (self.view !== 'search') self.pushView('search');
        console.warn('[OM] search ' + q + ' n=' + self.search.results.length +
          ' p' + self.search.page + '/' + self.search.pages);
      });
    },

    // ---------- 下载（照 randompic saveFrom）----------
    saveFrom: function (url, dir, name, cb) {
      var self = this;
      if (!url) { self.setToast('没有可下载的地址'); if (cb) cb(false); return; }
      var api = $falcon.jsapi;
      var dst = dir + '/' + name;
      self.setToast('下载中…');
      console.warn('[OM] dl ' + url.slice(0, 80) + ' -> ' + dst);

      var mkDir = function () { self.shell('mkdir -p "' + dir + '" 2>/dev/null; echo DIR=$?'); };
      var report = function (how) {
        var sz = self.sizeOf(dst);
        if (sz > 0) {
          self.setToast('已保存 ' + Math.round(sz / 1024) + 'KB');
          console.warn('[OM] SAVED ' + dst + ' size=' + sz + ' via=' + how);
          if (cb) cb(true);
        } else {
          self.setToast('保存失败（未落地）');
          console.warn('[OM] save fail size=0 via=' + how);
          if (cb) cb(false);
        }
      };
      var finalize = function (src, how) {
        self.shell('rm -rf "' + dst + '" 2>/dev/null');
        var out = self.shell('cp "' + src + '" "' + dst + '" 2>&1; echo RC=$?');
        console.warn('[OM] cp(' + how + ') ' + out);
        report(how);
      };
      var fallbackWget = function (reason) {
        // 设备无 curl（只有 busybox wget），且 --no-check-certificate 对明文 http 无害。
        console.warn('[OM] fallback wget: ' + reason);
        var tmp = '/tmp/om_' + Date.now() + '_' + name;
        self.shell('wget -q --no-check-certificate -T 120 -O "' + tmp + '" "' + url + '" 2>&1; echo RC=$?');
        if (self.sizeOf(tmp) > 0) { mkDir(); finalize(tmp, 'wget'); }
        else { self.setToast('下载失败（网络）'); if (cb) cb(false); }
      };
      var handle = function (v) {
        var p = cachePathOf(v);
        console.warn('[OM] dl ret path=' + p);
        if (p && self.sizeOf(p) > 0) { mkDir(); finalize(p, 'downloadFile'); return; }
        if (self.sizeOf(dst) > 0) { report('direct'); return; }
        fallbackWget('downloadFile bad result ' + describeVal(v));
      };

      var fn = null, owner = null;
      if (api.http && typeof api.http.downloadFile === 'function') { fn = api.http.downloadFile; owner = api.http; }
      else if (typeof api['http.downloadFile'] === 'function') { fn = api['http.downloadFile']; owner = api; }
      if (!fn) { fallbackWget('no downloadFile'); return; }

      // savePath 是「目录」，返回 result 形如 <savePath>/<hash>，之后 cp 到目标
      var dlDir = '/tmp/om_dl_' + Date.now();
      self.shell('mkdir -p "' + dlDir + '" 2>/dev/null; echo DLDIR=$?');
      mkDir();
      try {
        var r = fn.call(owner, { url: url, savePath: dlDir });
        if (r && typeof r.then === 'function') {
          r.then(function (v) { handle(v); })['catch'](function (e) {
            console.warn('[OM] dl reject ' + e);
            fallbackWget('promise reject');
          });
        } else handle(r);
      } catch (e) {
        console.warn('[OM] dl throw ' + e);
        fallbackWget('throw');
      }
    },

    saveCurImage: function () {
      var it = this.viewer.list[this.viewer.idx];
      if (!it) return;
      var u = it.full || it.thumb;
      // 下载必须走无 query 的路径式端点：downloadFile 会丢掉 ?u=
      var src = this.relay + '/f/img/' + this.encHex(u);
      // 扩展名从原始 URL 取，取不到按 jpg
      var ext = (function (s) {
        var m = /\.(jpg|jpeg|png|gif|webp|bmp)/i.exec(s || '');
        return m ? m[1].toLowerCase() : 'jpg';
      })(u);
      this.saveFrom(src, FS_PIC, 'om_' + Date.now() + '.' + ext);
    },

    saveVideo: function (v) {
      if (!v) return;
      var name = safeStr(v.name) || ('om_' + Date.now() + '.mp4');
      if (!/\.(mp4|m4v|webm|mov)$/i.test(name)) name = name.replace(/[\/\\:*?"<>|]/g, '_') + '.mp4';
      // 走 mediaUrl：/f/media 直链可用；附件（需登录）走 /f/attach
      this.saveFrom(this.mediaUrl(v), FS_VIDEO, name);
    },

    // ---------- 播放 ----------
    // 所有交给「下载 / 播放器」的地址都必须是无 query 的路径式端点：
    //   - downloadFile 会丢 query（实测）
    //   - bridge.Shell.openSystemVideo 吃本地路径，不吃 URL
    // src（/uploads/ 公开，游客也能 206）优先，附件（需登录）兜底。
    mediaUrl: function (v) {
      if (!v) return '';
      if (v.src) return this.relay + '/f/media/' + this.encHex(v.src);
      return this.attachUrl(v);
    },

    // 附件地址（需登录），仅当 src 不可用时作为退路
    attachUrl: function (v) {
      if (!v || !v.attach || !v.attach.id) return '';
      return this.relay + '/f/attach/' + this.enc(v.attach.id) + '/' +
        this.encHex(v.attach.key) + '/' +
        this.enc(safeStr(v.name) || 'v.mp4');
    },

    playVideo: function (v) {
      if (!v) return;
      this.player = { video: v, text: '正在准备视频…', playing: false };
      this.pushView('player');
      var url = this.mediaUrl(v);
      console.warn('[OM] play ' + url.slice(0, 100));
      // 主路：先落盘，再交给系统播放器（设备是 Buildroot，没有 am；
      // 系统播放入口只有 bridge.Shell.openSystemVideo(path)，且只认本地路径）。
      var self = this;
      var name = safeStr(v.name) || ('om_' + Date.now() + '.mp4');
      if (name.indexOf('.') < 0) name = name + '.mp4';
      name = name.replace(/[\/\\:*?"<>|]/g, '_');
      this.player.text = '正在下载到本地…';
      this.saveFrom(url, FS_VIDEO, name, function (ok) {
        if (!ok) {
          // 没登录时 /uploads/ 也可能 403，再试一次需登录的附件地址
          var au = self.attachUrl(v);
          if (au && au !== url) {
            self.player.text = '直链失败，改用登录附件…';
            self.saveFrom(au, FS_VIDEO, name, function (ok2) {
              if (!ok2) { self.player.text = '下载失败（该视频可能需要登录）'; return; }
              self.player.text = '已保存 ' + FS_VIDEO + '/' + name;
              self.openSystemVideo(FS_VIDEO + '/' + name, false);
            });
            return;
          }
          self.player.text = '下载失败，无法播放';
          return;
        }
        self.player.text = '已保存 ' + FS_VIDEO + '/' + name;
        self.openSystemVideo(FS_VIDEO + '/' + name, false);
      });
    },

    // 系统播放：bridge.Shell.openSystemVideo 是唯一官方入口（.so 里确认，
    // 错误串为 "openSystemVideo: path required" / "empty path"，吃本地路径）。
    // 末路才是跳设备自带「视频播放器」app（不带参数）。
    openSystemVideo: function (target, isUrl) {
      var path = safeStr(target);
      if (!path) return false;
      if (isUrl) {
        // URL 形态不属于 openSystemVideo 的契约，记一条日志后仍按路径试
        console.warn('[OM] openSystemVideo got url, expect local path');
      }
      try {
        if (typeof bridge !== 'undefined' && bridge && bridge.Shell &&
            typeof bridge.Shell.openSystemVideo === 'function') {
          var r = bridge.Shell.openSystemVideo(path);
          console.warn('[OM] openSystemVideo(' + path.slice(0, 80) + ') = ' + describeVal(r));
          if (r !== false && r !== 0 && r !== null && r !== undefined) return true;
        }
      } catch (e) {
        console.warn('[OM] openSystemVideo err: ' + e);
      }
      try {
        if (typeof $falcon !== 'undefined' && $falcon.navTo) {
          $falcon.navTo('falcon://8001661999525016/index', {});
          return true;
        }
      } catch (e) {}
      return false;
    },

    runProbe: function () {
      var self = this;
      this.probeBusy = true;
      this.probeLog = [];
      var L = function (s) { self.probeLog.push(s); console.warn('[P] ' + s); };

      L('relay = ' + this.relay);
      L('env.screenWidth = ' + (function () {
        try { return $falcon.env && $falcon.env.screenWidth ? $falcon.env.screenWidth : 'n/a'; }
        catch (e) { return 'err'; }
      })());

      // 1) bridge 模块表
      try {
        if (typeof bridge === 'undefined' || !bridge) L('bridge = 未注入');
        else {
          var names = [];
          for (var k in bridge) names.push(k);
          L('bridge = ' + names.join(','));
          var vn = [];
          if (bridge.Video) { for (var kv in bridge.Video) vn.push(kv); }
          L('bridge.Video = ' + vn.join(','));
          var fn = [];
          if (bridge.Files) { for (var kf in bridge.Files) fn.push(kf); }
          L('bridge.Files = ' + fn.join(','));
        }
      } catch (e) { L('bridge 探测异常: ' + e); }

      // 2) http.request 存在性
      try {
        var api = $falcon.jsapi;
        L('jsapi keys = ' + (function () { var a = []; for (var k2 in api) a.push(k2); return a.join(','); })());
      } catch (e) { L('jsapi 探测异常: ' + e); }

      // 3) 目录与 shell
      L('shell(echo hi) = ' + this.shell('echo hi'));
      L('pic dir size = ' + this.sizeOf(FS_PIC + '/.probe_none'));

      // 4) health
      this.apiGet('/api/health', function (o) {
        L('health = ' + (o ? JSON.stringify(o) : 'FAIL'));
        // 5) img 头 200 检测（只取字节数）
        self.probeBusy = false;
      });
    }
  }
};

// 绝对化（relay 返回的 media 都是绝对 URL；防御相对路径）
function self_abs(u) {
  u = safeStr(u);
  if (!u) return '';
  if (u.indexOf('//') === 0) return 'https:' + u;
  if (u.indexOf('http') === 0) return u;
  if (u.charAt(0) === '/') return 'https://www.omorashi.org' + u;
  return u;
}

// ---------- render ----------
function tx(_vm, cls, text, extra) {
  var data = { staticClass: [cls] };
  if (extra) {
    if (extra.on) data.on = extra.on;
    if (extra.key !== undefined) data.key = extra.key;
  }
  return _vm._c('text', data, [_vm._v(_vm._s(safeStr(text)))]);
}

// 设备点击不冒泡：容器与内部 text 都要绑 click，否则点文字无反应
function bindTap(node, handler) {
  if (!node || typeof node !== 'object') return;
  if (node.tag) {
    if (!node.data) node.data = {};
    if (!node.data.on) node.data.on = {};
    if (!node.data.on.click) node.data.on.click = function () { handler(); };
  }
  var ch = node.children;
  if (ch && ch.length) {
    for (var i = 0; i < ch.length; i++) bindTap(ch[i], handler);
  }
}

// 可点击的整块（点击不冒泡：容器与文字都绑）
// 注意：子元素必须是扁平数组，嵌套数组（[childFn()]）在设备渲染器里会整块丢失
function tapBlock(_vm, cls, childFn, handler) {
  var kids = childFn();
  if (!kids) kids = [];
  if (!Array.isArray(kids)) kids = [kids];
  for (var i = 0; i < kids.length; i++) bindTap(kids[i], handler);
  return _vm._c('div', {
    staticClass: [cls],
    on: { click: function () { handler(); } }
  }, kids);
}

var render = function () {
  var _vm = this;
  var _c = _vm._c;
  var kids = [];

  // 顶栏
  var topKids = [];
  topKids.push(_c('text', { staticClass: ['topTitle'] }, [_vm._v('OmoOrg')]));
  topKids.push(_c('div', {
    staticClass: ['topBtn'],
    on: { click: function () { _vm.ping(); _vm.loadForums(); } }
  }, [_c('text', { staticClass: ['topBtnText'], on: { click: function () { _vm.ping(); _vm.loadForums(); } } },
    [_vm._v('刷新')])]));
  topKids.push(_c('div', {
    staticClass: ['topBtn'],
    on: { click: function () { _vm.openSearch(); } }
  }, [_c('text', { staticClass: ['topBtnText'], on: { click: function () { _vm.openSearch(); } } },
    [_vm._v('搜索')])]));
  topKids.push(_c('div', {
    staticClass: ['topBtn'],
    on: { click: function () { _vm.pushView('probe'); } }
  }, [_c('text', { staticClass: ['topBtnText'], on: { click: function () { _vm.pushView('probe'); } } },
    [_vm._v('探针')])]));
  topKids.push(_c('div', {
    staticClass: ['topBtn'],
    on: { click: function () { _vm.settingsRelay = _vm.relay; _vm.pushView('settings'); } }
  }, [_c('text', { staticClass: ['topBtnText'], on: { click: function () { _vm.settingsRelay = _vm.relay; _vm.pushView('settings'); } } },
    [_vm._v('设置')])]));
  if (_vm.view !== 'home') {
    topKids.push(_c('div', {
      staticClass: ['topBtnOn'],
      on: { click: function () { _vm.goBack(); } }
    }, [_c('text', { staticClass: ['topBtnTextOn'], on: { click: function () { _vm.goBack(); } } },
      [_vm._v('返回')])]));
  }
  // root 的动态子节点必须带 key：跨视图增删子节点时无 key 会让框架错配节点（pager 被拉高吃掉半屏）
  kids.push(_c('div', { key: 'topbar', staticClass: ['topbar'] }, topKids));

  // 状态条
  if (_vm.errText) {
    kids.push(_c('div', { key: 'banner', staticClass: ['banner', 'bannerErr'] }, [
      _c('text', { staticClass: ['bannerTextErr'] }, [_vm._v(_vm._s(safeStr(_vm.errText)))])
    ]));
  } else if (_vm.view === 'home') {
    kids.push(_c('div', { key: 'banner', staticClass: ['banner'] }, [
      _c('text', { staticClass: ['bannerText'] }, [_vm._v(_vm._s(safeStr(_vm.healthText)))])
    ]));
  }

  // 下载/保存等轻提示（toast 只设值不渲染的话用户永远看不到结果）
  if (_vm.toast) {
    kids.push(_c('div', { key: 'toast', staticClass: ['toastBar'] },
      [_c('text', { staticClass: ['toastText'] }, [_vm._v(_vm._s(safeStr(_vm.toast)))])]));
  }

  // 主体
  var body = [];
  var searchPager = null;
  var i, j, s, f, t, p, imgs, vids;

  if (_vm.view === 'home') {
    if (_vm.busy && !_vm.sections.length) body.push(tx(_vm, 'loading', '加载中…'));
    if (!_vm.busy && !_vm.sections.length) body.push(tx(_vm, 'empty', '暂无板块（检查中转连接）'));
    for (i = 0; i < _vm.sections.length; i++) {
      s = _vm.sections[i];
      body.push(tx(_vm, 'secHead', safeStr(s.title).toUpperCase()));
      var fs = s.forums || [];
      for (j = 0; j < fs.length; j++) {
        f = fs[j];
        (function (ff) {
          body.push(tapBlock(_vm, 'card', function () {
            var ck = [];
            ck.push(_c('text', { staticClass: ['cardTitle'] }, [_vm._v(_vm._s(safeStr(ff.title)))]));
            if (ff.desc) {
              ck.push(_c('text', { staticClass: ['cardDesc'] },
                [_vm._v(_vm._s(shortText(ff.desc, 90)))]));
            }
            ck.push(_c('text', { staticClass: ['cardMeta'] },
              [_vm._v(_vm._s('帖子 ' + safeStr(ff.posts) + ' · 最近 ' + safeStr(ff.lastPostBy)))]));
            return ck;
          }, function () { _vm.openForum(ff.id, safeStr(ff.title), safeStr(ff.slug)); }));
        })(f);
      }
    }
  } else if (_vm.view === 'forum') {
    body.push(tx(_vm, 'secHead', safeStr(_vm.forum.title)));
    if (_vm.busy) body.push(tx(_vm, 'loading', '加载中…'));
    if (!_vm.busy && !_vm.forum.topics.length && !_vm.errText) body.push(tx(_vm, 'empty', '本页暂无话题'));
    if (!_vm.busy && !_vm.forum.topics.length && _vm.errText) {
      body.push(tapBlock(_vm, 'btn', function () {
        return [_c('text', { staticClass: ['btnText'] }, [_vm._v('重新加载本页')])];
      }, function () { _vm.loadForum(_vm.forum.page || 1); }));
    }
    for (i = 0; i < _vm.forum.topics.length; i++) {
      t = _vm.forum.topics[i];
      (function (tt) {
        body.push(tapBlock(_vm, 'row', function () {
          var ck = [];
          var titleKids = [];
          if (tt.pinned) titleKids.push(_c('text', { staticClass: ['tagPin'] }, [_vm._v('置顶')]));
          if (tt.locked) titleKids.push(_c('text', { staticClass: ['tagLock'] }, [_vm._v('锁')]));
          titleKids.push(_c('text', { staticClass: ['rowTitle'] },
            [_vm._v(_vm._s(shortText(safeStr(tt.title), 42)))]));
          ck.push(_c('div', { staticClass: ['rowTitle'], style: { display: 'flex', flexDirection: 'row' } }, titleKids));
          ck.push(_c('text', { staticClass: ['rowMeta'] },
            [_vm._v(_vm._s(safeStr(tt.author) + ' · 回复 ' + safeStr(tt.replies) +
              ' · 查看 ' + safeStr(tt.views)))]));
          return ck;
        }, function () { _vm.openTopic(tt.id); }));
      })(t);
    }
  } else if (_vm.view === 'topic') {
    body.push(tx(_vm, 'secHead', shortText(safeStr(_vm.topic.title), 60)));
    if (_vm.busy) body.push(tx(_vm, 'loading', '加载中…'));
    for (i = 0; i < _vm.topic.posts.length; i++) {
      p = _vm.topic.posts[i];
      body.push(_vm.renderPost(p, i));
    }
    if (!_vm.busy && !_vm.topic.posts.length && !_vm.errText) body.push(tx(_vm, 'empty', '本页暂无内容'));
    if (!_vm.busy && !_vm.topic.posts.length && _vm.errText) {
      body.push(tapBlock(_vm, 'btn', function () {
        return [_c('text', { staticClass: ['btnText'] }, [_vm._v('重新加载本页')])];
      }, function () { _vm.loadTopic(_vm.topic.page || 1); }));
    }
  } else if (_vm.view === 'viewer') {
    // 全屏由独立分支渲染
    return _vm.renderViewer();
  } else if (_vm.view === 'settings') {
    // 设备上没有可用 input 标签，一律「点一下 -> 系统输入法 -> 回填」
    body.push(tx(_vm, 'fieldLabel', '中转地址（PC 上跑 relay.py 的地址）'));
    body.push(tapBlock(_vm, 'input', function () {
      return [_c('text', { staticClass: ['inputValue'] },
        [_vm._v(_vm._s(safeStr(_vm.settingsRelay) || DEFAULT_RELAY))])];
    }, function () { _vm.editField('relay'); }));
    body.push(_c('div', {
      staticClass: ['btn'], on: { click: function () { _vm.saveRelay(); } }
    }, [_c('text', { staticClass: ['btnText'], on: { click: function () { _vm.saveRelay(); } } },
      [_vm._v('保存并测试')])]));
    body.push(tx(_vm, 'logLine', '状态：' + (safeStr(_vm.healthText) || '未知')));

    body.push(tx(_vm, 'fieldLabel', '账号'));
    body.push(tapBlock(_vm, 'input', function () {
      return [_c('text', { staticClass: ['inputValue'] },
        [_vm._v(_vm._s(safeStr(_vm.loginUser) || 'username'))])];
    }, function () { _vm.editField('user'); }));
    body.push(tx(_vm, 'fieldLabel', '密码'));
    body.push(tapBlock(_vm, 'input', function () {
      return [_c('text', { staticClass: ['inputValue'] },
        [_vm._v(_vm._s(_vm.loginPass ? '••••••' : 'password'))])];
    }, function () { _vm.editField('pass'); }));
    body.push(_c('div', {
      staticClass: ['btn'], on: { click: function () { _vm.doLogin(); } }
    }, [_c('text', { staticClass: ['btnText'], on: { click: function () { _vm.doLogin(); } } },
      [_vm._v(_vm.loggedIn ? '重新登录' : '登录')])]));
    body.push(_c('div', {
      staticClass: ['btn', 'btnGray'], on: { click: function () { _vm.doLogout(); } }
    }, [_c('text', { staticClass: ['btnTextGray'], on: { click: function () { _vm.doLogout(); } } },
      [_vm._v('登出')])]));
    body.push(tx(_vm, 'logLine', '当前：' + (_vm.loggedIn ? '已登录 ' + _vm.user : '未登录')));
    body.push(tx(_vm, 'logLine', '图片目录：' + FS_PIC));
    body.push(tx(_vm, 'logLine', '视频目录：' + FS_VIDEO));
  } else if (_vm.view === 'search') {
    body.push(tapBlock(_vm, 'input', function () {
      return [_c('text', { staticClass: ['inputValue'] },
        [_vm._v(_vm._s(safeStr(_vm.searchKey) || '点这里输入搜索关键词'))])];
    }, function () { _vm.editField('search'); }));
    body.push(_c('div', {
      staticClass: ['btn'], on: { click: function () { _vm.search.page = 1; _vm.doSearch(); } }
    }, [_c('text', { staticClass: ['btnText'], on: { click: function () { _vm.search.page = 1; _vm.doSearch(); } } },
      [_vm._v('搜索')])]));
    if (_vm.busy) body.push(tx(_vm, 'loading', '搜索中…'));
    if (!_vm.busy && _vm.search.key && !_vm.search.results.length) {
      body.push(tx(_vm, 'empty', '没有结果'));
    }
    for (i = 0; i < _vm.search.results.length; i++) {
      t = _vm.search.results[i];
      (function (tt) {
        body.push(tapBlock(_vm, 'row', function () {
          var ck = [];
          ck.push(_c('text', { staticClass: ['rowTitle'] },
            [_vm._v(_vm._s(shortText(safeStr(tt.title), 46)))]));
          ck.push(_c('text', { staticClass: ['rowMeta'] },
            [_vm._v(_vm._s(safeStr(tt.author) + ' · ' + safeStr(tt.forum) +
              ' · ' + safeStr(tt.time)))]));
          return ck;
        }, function () {
          if (tt.topicId) _vm.openTopic(tt.topicId);
          else _vm.errText = '这条结果没有帖子 ID';
        }));
      })(t);
    }
    // 搜索分页条必须排在主体之后（曾经 push 到 kids，结果跑到列表上方）
    if (_vm.search.pages > 1) {
      var sf = [];
      sf.push(_c('div', {
        staticClass: _vm.search.page > 1 ? ['pagerBtn'] : ['pagerBtn', 'pagerBtnOff'],
        on: { click: function () { if (_vm.search.page > 1) { _vm.search.page--; _vm.doSearch(); } } }
      }, [_c('text', { staticClass: _vm.search.page > 1 ? ['pagerText'] : ['pagerTextOff'] },
        [_vm._v('‹ 上一页')])]));
      sf.push(tx(_vm, 'pagerLabel', _vm.search.page + ' / ' + _vm.search.pages));
      sf.push(_c('div', {
        staticClass: _vm.search.page < _vm.search.pages ? ['pagerBtn'] : ['pagerBtn', 'pagerBtnOff'],
        on: { click: function () { if (_vm.search.page < _vm.search.pages) { _vm.search.page++; _vm.doSearch(); } } }
      }, [_c('text', { staticClass: _vm.search.page < _vm.search.pages ? ['pagerText'] : ['pagerTextOff'] },
        [_vm._v('下一页 ›')])]));
      searchPager = _c('div', { key: 'searchPager', staticClass: ['pager'] }, sf);
    }
  } else if (_vm.view === 'player') {
    var vv = _vm.player.video || {};
    body.push(tx(_vm, 'secHead', shortText(safeStr(vv.name) || '视频', 50)));
    body.push(tx(_vm, 'logLine', safeStr(_vm.player.text)));
    body.push(_c('div', {
      staticClass: ['btn'], on: { click: function () { _vm.playVideo(vv); } }
    }, [_c('text', { staticClass: ['btnText'], on: { click: function () { _vm.playVideo(vv); } } },
      [_vm._v('调起系统播放器')])]));
    body.push(_c('div', {
      staticClass: ['btn'], on: { click: function () { _vm.saveVideo(vv); } }
    }, [_c('text', { staticClass: ['btnText'], on: { click: function () { _vm.saveVideo(vv); } } },
      [_vm._v('保存到视频目录')])]));
    if (vv.attach && vv.attach.id) {
      body.push(tx(_vm, 'logLine', '附件 id=' + vv.attach.id));
    }
    body.push(tx(_vm, 'logLine', '源：' + shortText(safeStr(vv.src), 90)));
  } else if (_vm.view === 'probe') {
    body.push(_c('div', {
      staticClass: ['btn'], on: { click: function () { _vm.runProbe(); } }
    }, [_c('text', { staticClass: ['btnText'], on: { click: function () { _vm.runProbe(); } } },
      [_vm._v(_vm.probeBusy ? '探测中…' : '开始探测')])]));
    for (i = 0; i < _vm.probeLog.length; i++) {
      body.push(tx(_vm, 'logLine', _vm.probeLog[i]));
    }
  }

  // 滚动交给原生 scroller（div 不会滚动；device 上原生手势才顺滑）
  kids.push(_c('div', { key: 'body', staticClass: ['body'] }, [
    _c('scroller', {
      staticClass: ['scroll'],
      attrs: {
        scrollDirection: 'vertical', 'scroll-direction': 'vertical',
        showScrollbar: false, 'show-scrollbar': false,
        overScroll: 24, 'over-scroll': 24, overFling: 60, 'over-fling': 60
      }
    }, [_c('div', { staticClass: ['scrollInner'] }, body)])
  ]));

  // 搜索分页条（主体之后）
  if (searchPager) kids.push(searchPager);

  // 分页条
  if (_vm.view === 'forum' || _vm.view === 'topic') {
    var cur = _vm.view === 'forum' ? _vm.forum : _vm.topic;
    var footer = [];
    footer.push(_c('div', {
      staticClass: cur.page > 1 ? ['pagerBtn'] : ['pagerBtn', 'pagerBtnOff'],
      on: { click: function () { if (cur.page > 1) { _vm.view === 'forum' ? _vm.loadForum(cur.page - 1) : _vm.loadTopic(cur.page - 1); } } }
    }, [_c('text', { staticClass: cur.page > 1 ? ['pagerText'] : ['pagerTextOff'] },
      [_vm._v('‹ 上一页')])]));
    footer.push(tx(_vm, 'pagerLabel', cur.page + ' / ' + cur.pages));
    footer.push(_c('div', {
      staticClass: cur.page < cur.pages ? ['pagerBtn'] : ['pagerBtn', 'pagerBtnOff'],
      on: { click: function () { if (cur.page < cur.pages) { _vm.view === 'forum' ? _vm.loadForum(cur.page + 1) : _vm.loadTopic(cur.page + 1); } } }
    }, [_c('text', { staticClass: cur.page < cur.pages ? ['pagerText'] : ['pagerTextOff'] },
      [_vm._v('下一页 ›')])]));
    kids.push(_c('div', { key: 'pager', staticClass: ['pager'] }, footer));
  }

  return _c('div', { staticClass: ['root'] }, kids);
};

var staticRenderFns = [];

// 帖子渲染（挂到 script.methods 之外的辅助，用 _vm 调用）
script.methods.renderPost = function (post, idx) {
  var _vm = this;
  var _c = _vm._c;
  var box = [];

  var head = [];
  head.push(_c('text', { staticClass: ['postAuthor'] },
    [_vm._v(_vm._s(safeStr(post.author) || '匿名'))]));
  if (post.group) head.push(_c('text', { staticClass: ['postGroup'] }, [_vm._v(_vm._s(safeStr(post.group)))]));
  head.push(_c('text', { staticClass: ['postTime'] },
    [_vm._v(_vm._s(safeStr(post.timeText) || safeStr(post.time)))]));
  box.push(_c('div', { staticClass: ['postHead'] }, head));

  if (post.quoted) {
    box.push(_c('div', { staticClass: ['quote'] }, [
      _c('text', { staticClass: ['quoteText'] }, [_vm._v(_vm._s(shortText(post.quoted, 160)))])
    ]));
  }

  var body = safeStr(post.body);
  var parts = body.split(/\n{2,}/);
  for (var i = 0; i < parts.length; i++) {
    var seg = parts[i].replace(/^\s+|\s+$/g, '');
    if (!seg) continue;
    box.push(_c('text', { staticClass: ['postPara'] }, [_vm._v(_vm._s(seg))]));
  }

  // 图片
  var imgs = post.images || [];
  if (imgs.length) {
    box.push(_c('text', { staticClass: ['mediaHead'] },
      [_vm._v('图片 ' + imgs.length + ' 张（点击放大）')]));
    var list = [];
    for (var m = 0; m < imgs.length; m++) {
      list.push({ thumb: safeStr(imgs[m].thumb) || safeStr(imgs[m].full),
                  full: safeStr(imgs[m].full) || safeStr(imgs[m].thumb) });
    }
    var wrap = [];
    for (var n = 0; n < list.length; n++) {
      (function (mm, theList) {
        var item = theList[mm] || {};
        var src = _vm.relay + '/api/img?u=' + _vm.enc(item.thumb || item.full);
        wrap.push(_c('image', {
          key: 'p' + idx + '_i' + mm + '_' + _vm.viewer.key,
          staticClass: ['thumb'],
          attrs: { src: src, resize: 'contain' },
          on: { click: function () { _vm.openViewer(theList, mm); } }
        }));
      })(n, list);
    }
    box.push(_c('div', { staticClass: ['thumbWrap'] }, wrap));
  }

  // 视频
  var vids = post.videos || [];
  for (var k = 0; k < vids.length; k++) {
    (function (vv) {
      box.push(_c('div', {
        staticClass: ['vidRow'],
        on: { click: function () { _vm.openPlayer(vv); } }
      }, [
        _c('text', { staticClass: ['vidIcon'], on: { click: function () { _vm.openPlayer(vv); } } },
          [_vm._v('▶')]),
        _c('text', { staticClass: ['vidName'], on: { click: function () { _vm.openPlayer(vv); } } },
          [_vm._v(_vm._s(shortText(safeStr(vv.name) || '视频', 34)))]),
        _c('text', { staticClass: ['vidSize'] }, [_vm._v(_vm._s(safeStr(vv.sizeText) || ''))])
      ]));
    })(vids[k]);
  }

  return _c('div', { staticClass: ['post'] }, box);
};

// 全屏图片查看
script.methods.renderViewer = function () {
  var _vm = this;
  var _c = _vm._c;
  var v = _vm.viewer;
  var n = v.list.length;

  // transform 必须是字符串挂在包裹 div 上（randompic:2125 实测），
  // 直接给 image 传对象 style 不生效。
  var canvasStyle = 'transform: translate(' + Math.round(v.x) + 'px, ' + Math.round(v.y) +
    'px) scale(' + v.zoom + '); transform-origin: center center;';

  var bar = [];
  bar.push(_c('text', { staticClass: ['fsLabel'] },
    [_vm._v((v.idx + 1) + ' / ' + n + '   ' + Math.round(v.zoom * 100) + '%')]));
  bar.push(_c('div', { staticClass: ['topBtn'], on: { click: function () { _vm.viewerPrev(); } } },
    [_c('text', { staticClass: ['topBtnText'], on: { click: function () { _vm.viewerPrev(); } } }, [_vm._v('◀')])]));
  bar.push(_c('div', { staticClass: ['topBtn'], on: { click: function () { _vm.viewerNext(); } } },
    [_c('text', { staticClass: ['topBtnText'], on: { click: function () { _vm.viewerNext(); } } }, [_vm._v('▶')])]));
  bar.push(_c('div', { staticClass: ['topBtn'], on: { click: function () { _vm.saveCurImage(); } } },
    [_c('text', { staticClass: ['topBtnText'], on: { click: function () { _vm.saveCurImage(); } } }, [_vm._v('保存')])]));
  bar.push(_c('div', { staticClass: ['topBtnOn'], on: { click: function () { _vm.goBack(); } } },
    [_c('text', { staticClass: ['topBtnTextOn'], on: { click: function () { _vm.goBack(); } } }, [_vm._v('关闭')])]));

  var stage = _c('div', {
    staticClass: ['fsStage'],
    on: {
      touchstart: function (e) { _vm.onViewerTouchStart(e); },
      touchmove: function (e) { _vm.onViewerTouchMove(e); },
      touchend: function (e) { _vm.onViewerTouchEnd(e); }
    }
  }, [
    _c('div', { staticClass: ['fsCanvas'], style: canvasStyle }, [
      _c('image', {
        key: 'fs_' + v.key,
        staticClass: ['fsImg'],
        attrs: { src: _vm.viewerSrc(), resize: 'contain' }
      })
    ])
  ]);

  var foot = [];
  foot.push(_c('div', { staticClass: ['topBtn'], on: { click: function () { _vm.zoomOut(); } } },
    [_c('text', { staticClass: ['topBtnText'], on: { click: function () { _vm.zoomOut(); } } }, [_vm._v('－')])]));
  foot.push(_c('text', { staticClass: ['fsZoomLabel'] }, [_vm._v(Math.round(v.zoom * 100) + '%')]));
  foot.push(_c('div', { staticClass: ['topBtn'], on: { click: function () { _vm.zoomIn(); } } },
    [_c('text', { staticClass: ['topBtnText'], on: { click: function () { _vm.zoomIn(); } } }, [_vm._v('＋')])]));
  foot.push(_c('div', { staticClass: ['topBtn'], on: { click: function () { _vm.zoomReset(); } } },
    [_c('text', { staticClass: ['topBtnText'], on: { click: function () { _vm.zoomReset(); } } }, [_vm._v('1:1')])]));

  return _c('div', { staticClass: ['fsRoot'] }, [
    _c('div', { staticClass: ['fsBar'] }, bar),
    stage,
    _c('div', { staticClass: ['fsFoot'] }, foot)
  ]);
};

// 组件导出
var _exports = script;
_exports.render = render;
_exports.staticRenderFns = staticRenderFns;
_exports._compiled = true;
_exports._scopeId = 'data-v-omor';
_exports.themes = {};
_exports.style = Object.assign({}, style_0['_']);
_exports.__file = 'pages/index/index.js';

var IndexComponent = _exports;

class PageIndex extends BasePage {
  constructor() { super(); }
  onLoad(options) {
    super.onLoad(options);
    console.warn('[OM] PageIndex onLoad');
    this.setRootComponent(IndexComponent);
    console.warn('[OM] setRootComponent ok');
  }
}

export { PageIndex as default };
