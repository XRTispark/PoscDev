/* ============================================================================
 * 笔上 WorkBuddy v0.2.0 —— S6P/CVI 词典笔客户端
 * ----------------------------------------------------------------------------
 * 纯明文 JS 单文件包（single-js-bundle），不依赖 qjsc / 原生库 / 电脑端。
 * 设备：QuickJS 20200705，640x260 横屏逻辑区，无 canvas / 无 SSE / 无 WebSocket。
 *
 * 登录（已验证）：
 *   POST /auth-v2/realms/copilot/signin/device-auth/authorize  {}  → user_code + Cookie
 *   手机微信小程序 wx907c65e5e107ddcf 确认
 *   POST /auth-v2/realms/copilot/signin/device-auth/status     {}  （带 Cookie）
 * 兜底：手机验证码 /signin/phone/{login,sms,verify} + /signin/finalize
 *
 * 业务：www.workbuddy.cn 网页会话，聊天显式 stream:false。端点集中在 API。
 * ========================================================================== */

var VER = '0.2.0';
var BASE = globalThis.__WB_BASE || 'https://www.workbuddy.cn';
var AUTH_BASE = BASE + '/auth-v2/realms/copilot';
var MINI_APPID = 'wx907c65e5e107ddcf';
var CB = BASE + '/login/signin-callback';

/* ---------------------------------------------------------------- 工具 */

function wbLog(m) {
  try { console.warn('[WB] ' + m); } catch (e) {}
  try {
    var a = JSON.parse(DBG.get('wb_log') || '[]');
    a.push(new Date().toISOString().slice(11, 19) + ' ' + String(m).slice(0, 240));
    while (a.length > 30) a.shift();
    DBG.set('wb_log', JSON.stringify(a));
  } catch (e) {}
}

function bytesToStr(r) {
  if (r === null || r === undefined) return '';
  if (typeof r === 'string') return r;
  if (typeof r === 'object' && r.result !== undefined) return bytesToStr(r.result);
  if (typeof r === 'object' && r.data !== undefined &&
      (typeof r.data === 'string' || Object.prototype.toString.call(r.data) === '[object Array]')) {
    return bytesToStr(r.data);
  }
  try {
    var u = new Uint8Array(r), o = '', i = 0, b;
    while (i < u.length) {
      b = u[i];
      if (b < 0x80) { o += String.fromCharCode(b); i += 1; }
      else if (b < 0xE0) { o += String.fromCharCode(((b & 0x1F) << 6) | (u[i + 1] & 0x3F)); i += 2; }
      else if (b < 0xF0) { o += String.fromCharCode(((b & 0x0F) << 12) | ((u[i + 1] & 0x3F) << 6) | (u[i + 2] & 0x3F)); i += 3; }
      else {
        var cp = ((b & 7) << 18) | ((u[i + 1] & 0x3F) << 12) | ((u[i + 2] & 0x3F) << 6) | (u[i + 3] & 0x3F);
        cp -= 0x10000;
        o += String.fromCharCode(0xD800 + (cp >> 10), 0xDC00 + (cp & 0x3FF));
        i += 4;
      }
    }
    return o;
  } catch (e) { return ''; }
}

function tryJson(s) { if (!s) return null; try { return JSON.parse(s); } catch (e) { return null; } }
function strOf(v) { if (v === null || v === undefined) return ''; if (typeof v === 'string') return v; try { return JSON.stringify(v); } catch (e) { return String(v); } }
function nowSec() { return Math.floor(Date.now() / 1000); }
function rand() { var s = '', a = 'abcdefghijklmnopqrstuvwxyz0123456789'; for (var i = 0; i < 16; i++) s += a.charAt(Math.floor(Math.random() * 36)); return s; }

/* ---------------------------------------------------------------- 存储 */

var MEM = {};
var DBG = {
  get: function (k) { return MEM[k] !== undefined ? MEM[k] : ''; },
  set: function (k, v) { MEM[k] = String(v); }
};

function sGet(k) {
  return new Promise(function (res) {
    try {
      if (!$falcon.jsapi || !$falcon.jsapi.storage) { res(DBG.get(k)); return; }
      $falcon.jsapi.storage.getStorage({ key: k }).then(function (r) {
        var v = r && r.data != null ? String(r.data) : '';
        if (v) MEM[k] = v;
        res(v || DBG.get(k));
      }, function () { res(DBG.get(k)); });
    } catch (e) { res(DBG.get(k)); }
  });
}

function sSet(k, v) {
  v = String(v);
  MEM[k] = v;
  return new Promise(function (res) {
    try {
      if (!$falcon.jsapi || !$falcon.jsapi.storage) { res(false); return; }
      $falcon.jsapi.storage.setStorage({ key: k, data: v }).then(function () { res(true); }, function () { res(false); });
    } catch (e) { res(false); }
  });
}

/* >6KB 分片存储，避免单值上限 */
function storeGet(k) {
  return sGet(k).then(function (h) {
    if (!h) return '';
    if (h.indexOf('chunked:') !== 0) return h;
    var n = parseInt(h.slice(8), 10) || 0, parts = [], p = Promise.resolve();
    for (var i = 0; i < n; i++) {
      (function (i2) {
        p = p.then(function () { return sGet(k + '#' + i2); }).then(function (s) { parts.push(s); });
      })(i);
    }
    return p.then(function () { return parts.join(''); });
  });
}

function storeSet(k, v) {
  v = String(v);
  if (v.length <= 6144) return sSet(k, v);
  var parts = [];
  for (var i = 0; i < v.length; i += 4096) parts.push(v.slice(i, i + 4096));
  var p = Promise.resolve();
  for (var j = 0; j < parts.length; j++) {
    (function (idx) { p = p.then(function () { return sSet(k + '#' + idx, parts[idx]); }); })(j);
  }
  return p.then(function () { return sSet(k, 'chunked:' + parts.length); });
}

function storeClear(prefix) {
  var ks = Object.keys(MEM).filter(function (k) { return k.indexOf(prefix) === 0; });
  var p = Promise.resolve();
  ks.forEach(function (k) { p = p.then(function () { return sSet(k, ''); }); });
  return p;
}

/* ---------------------------------------------------------------- 登录态 */

var AUTH = { token: '', refresh: '', exp: 0, cookie: '', enterpriseId: '', phone: '' };

function loadAuth() {
  return storeGet('wb_auth').then(function (s) {
    var o = tryJson(s);
    if (o && typeof o === 'object') {
      AUTH.token = o.token || '';
      AUTH.refresh = o.refresh || '';
      AUTH.exp = o.exp || 0;
      AUTH.cookie = o.cookie || '';
      AUTH.enterpriseId = o.enterpriseId || '';
      AUTH.phone = o.phone || '';
    }
    return AUTH;
  });
}

function saveAuth() { return storeSet('wb_auth', JSON.stringify(AUTH)); }

function isAuthed() {
  if (!AUTH.token && !AUTH.cookie) return false;
  if (AUTH.exp && nowSec() > AUTH.exp - 30) return false;
  return true;
}

function clearAuth() {
  AUTH.token = ''; AUTH.refresh = ''; AUTH.exp = 0; AUTH.cookie = ''; AUTH.enterpriseId = ''; AUTH.phone = '';
  return storeSet('wb_auth', '');
}

/* ---------------------------------------------------------------- HTTP */

/* v0.2 修复：Cookie 与 Bearer 同时发送；同名 Cookie 去重 */
function cookieAdd(extra) {
  if (!extra) return AUTH.cookie;
  var map = {};
  (AUTH.cookie || '').split(/;\s*/).concat(extra.split(/;\s*/)).forEach(function (kv) {
    if (!kv) return;
    var i = kv.indexOf('=');
    if (i > 0) map[kv.slice(0, i).trim()] = kv.slice(i + 1).trim();
  });
  return Object.keys(map).map(function (k) { return k + '=' + map[k]; }).join('; ');
}

function headers(extra, withAuth) {
  var h = ['Accept: application/json', 'Content-Type: application/json'];
  if (withAuth !== false) {
    if (AUTH.cookie) h.push('Cookie: ' + AUTH.cookie);
    if (AUTH.token) h.push('Authorization: Bearer ' + AUTH.token);
  }
  if (extra) for (var i = 0; i < extra.length; i++) h.push(extra[i]);
  return h;
}

function parseCookie(res) {
  try {
    var hs = res && res.headers;
    if (!hs) return '';
    var raw = hs['set-cookie'] || hs['Set-Cookie'];
    if (!raw) return '';
    if (Object.prototype.toString.call(raw) === '[object Array]') raw = raw.join(',');
    var out = [];
    String(raw).split(/,(?=\s*[A-Za-z0-9_\-]+=)/).forEach(function (one) {
      var kv = one.split(';')[0].trim();
      if (kv.indexOf('=') > 0) out.push(kv);
    });
    return out.join('; ');
  } catch (e) { return ''; }
}

/* opt: {path,method,body,timeout,rawUrl,auth,headers,noauth} */
function wbRequest(opt) {
  var url = opt.rawUrl || ((opt.auth ? AUTH_BASE : BASE) + opt.path);
  var method = opt.method || 'GET';
  var params = {
    url: url,
    method: method,
    headers: opt.headers || headers(null, !opt.noauth),
    timeout: opt.timeout || 15
  };
  if (opt.body !== undefined && method !== 'GET') params.data = JSON.stringify(opt.body);
  wbLog(method + ' ' + (opt.path || url).slice(0, 90));
  return new Promise(function (resolve) {
    var done = false;
    function fin(v) { if (!done) { done = true; resolve(v); } }
    try {
      $falcon.jsapi.http.request(params).then(function (res) {
        var txt = bytesToStr(res);
        var sc = res && (res.statusCode || res.status);
        var ck = parseCookie(res);
        if (ck) {
          AUTH.cookie = cookieAdd(ck);
          saveAuth();
        }
        fin({ ok: !sc || (sc >= 200 && sc < 400), status: sc || 0, json: tryJson(txt), text: txt, res: res });
      }, function (err) {
        wbLog('失败 ' + strOf(err).slice(0, 120));
        fin({ ok: false, status: 0, json: null, text: '', error: strOf(err) });
      });
    } catch (e) {
      wbLog('异常 ' + strOf(e).slice(0, 120));
      fin({ ok: false, status: 0, json: null, text: '', error: strOf(e) });
    }
  });
}

function bodyOf(r) {
  var j = r.json || {};
  return j.data !== undefined && j.data !== null ? j.data : j;
}

/* ---------------------------------------------------------------- API */

var API = {
  /* ---- 登录 ---- */

  authStart: function (alias) {
    var q = '?platform=web&redirect_uri=' + encodeURIComponent(CB) + '&state=' + rand();
    return wbRequest({ path: '/signin/' + alias + '/login' + q, auth: true }).then(function (r) {
      var d = bodyOf(r);
      return { ok: r.ok, sessionState: d.session_state || '', raw: r };
    });
  },

  deviceAuthorize: function () {
    return wbRequest({ path: '/signin/device-auth/authorize', method: 'POST', auth: true, body: {} }).then(function (r) {
      var d = bodyOf(r);
      wbLog('device authorize user_code=' + (d.user_code ? 'ok' : 'none') + ' cookie=' + (AUTH.cookie ? 'yes' : 'no'));
      return {
        ok: r.ok && !!d.user_code,
        userCode: d.user_code || '',
        expiresIn: d.expires_in || 600,
        pollInterval: (d.poll_interval_sec || 2) * 1000,
        raw: r
      };
    });
  },

  deviceStatus: function () {
    if (!AUTH.cookie) return Promise.resolve({ ok: false, status: 'no_cookie', data: {} });
    return wbRequest({ path: '/signin/device-auth/status', method: 'POST', auth: true, body: {} }).then(function (r) {
      var d = bodyOf(r);
      return { ok: r.ok, status: d.status || '', data: d, raw: r };
    });
  },

  sendSms: function (ss, phone) {
    return wbRequest({ path: '/signin/phone/sms', method: 'POST', auth: true, body: { session_state: ss, phone: phone } })
      .then(function (r) {
        var d = bodyOf(r);
        return { ok: r.ok, status: d.status || '', captcha: d.status === 'captcha_required', raw: r };
      });
  },

  verifyPhone: function (ss, phone, code) {
    return wbRequest({ path: '/signin/phone/verify', method: 'POST', auth: true, body: { session_state: ss, phone: phone, sms_code: code } })
      .then(function (r) {
        var d = bodyOf(r);
        return { ok: r.ok, status: d.status || '', ticket: d.ticket || '', raw: r };
      });
  },

  finalize: function (ticket, ss) {
    var q = '?ticket=' + encodeURIComponent(ticket) + '&response_type=token&session_state=' + encodeURIComponent(ss || '');
    return wbRequest({ path: '/signin/finalize' + q, auth: true }).then(function (r) {
      var d = bodyOf(r);
      if (!d.access_token) return { ok: false, raw: r };
      AUTH.token = d.access_token;
      AUTH.refresh = d.refresh_token || '';
      AUTH.exp = d.expires_in ? nowSec() + Number(d.expires_in) : 0;
      AUTH.enterpriseId = d.enterprise_id || AUTH.enterpriseId;
      return saveAuth().then(function () { return { ok: true, raw: r }; });
    });
  },

  /* 设备码状态里可能直接给 token，也可能给 ticket */
  applyDeviceResult: function (d, ss) {
    if (d.access_token || d.token) {
      AUTH.token = d.access_token || d.token;
      AUTH.refresh = d.refresh_token || '';
      AUTH.exp = d.expires_in ? nowSec() + Number(d.expires_in) : 0;
      AUTH.enterpriseId = d.enterprise_id || AUTH.enterpriseId;
      return saveAuth().then(function () { return { ok: true }; });
    }
    if (d.ticket) return API.finalize(d.ticket, d.session_state || ss || '');
    return Promise.resolve({ ok: false });
  },

  userInfo: function () {
    return wbRequest({ path: '/api/v2/auth/userinfo' }).then(function (r) { return bodyOf(r); });
  },

  /* ---- 业务 [路径待取证，失败会在 UI 显式提示] ---- */

  sessions: function () {
    return wbRequest({ path: '/api/v2/conversation/list?page=1&pageSize=20' }).then(function (r) {
      var d = bodyOf(r);
      return d.list || d.items || d.conversations || d.sessionSet || [];
    });
  },

  messages: function (cid) {
    if (!cid) return Promise.resolve([]);
    return wbRequest({ path: '/api/v2/conversation/messages?conversation_id=' + encodeURIComponent(cid) + '&pageSize=30' })
      .then(function (r) {
        var d = bodyOf(r);
        var list = d.list || d.items || d.messages || [];
        return list.map(function (m) {
          return { role: m.role === 'assistant' ? 'assistant' : 'user', text: m.content || m.text || '' };
        });
      });
  },

  models: function () {
    return wbRequest({ path: '/api/v2/models' }).then(function (r) {
      var d = bodyOf(r);
      return d.list || d.models || d.items || [];
    });
  },

  sendMessage: function (cid, model, text) {
    return wbRequest({
      path: '/api/v2/engines/chat/infer',
      method: 'POST',
      timeout: 60,
      body: { stream: false, model: model || '', conversation_id: cid || '', messages: [{ role: 'user', content: text }] }
    }).then(function (r) {
      var d = bodyOf(r), reply = '';
      if (typeof d === 'string') reply = d;
      else if (d.content) reply = strOf(d.content);
      else if (d.answer) reply = strOf(d.answer);
      else if (d.text) reply = strOf(d.text);
      else if (d.message && d.message.content) reply = strOf(d.message.content);
      else if (d.choices && d.choices[0] && d.choices[0].message) reply = strOf(d.choices[0].message.content);
      if (!reply && r.text && !r.json) reply = r.text;
      return { ok: r.ok && !!reply, reply: reply, cid: d.conversation_id || cid || '', raw: r };
    });
  },

  credits: function () {
    var paths = ['/billing/meter/balance', '/billing/meter/credit', '/billing/meter/summary'], i = 0;
    function next() {
      if (i >= paths.length) return Promise.resolve(null);
      var p = paths[i++];
      return wbRequest({ path: p }).then(function (r) {
        var d = bodyOf(r);
        if (r.ok && (d.balance !== undefined || d.credit !== undefined || d.total !== undefined)) {
          return {
            balance: d.balance !== undefined ? d.balance : (d.credit !== undefined ? d.credit : d.total),
            checkedIn: !!(d.checked_in || d.checkedIn || d.today_checked),
            streak: d.streak_days || d.streak || 0
          };
        }
        return next();
      }, function () { return next(); });
    }
    return next();
  },

  checkin: function () {
    return wbRequest({ path: '/billing/meter/daily-checkin', method: 'POST', body: {} }).then(function (r) {
      var d = bodyOf(r);
      var msg = strOf(r.json || r.text);
      var already = /already|已签|done/i.test(msg);
      return { ok: r.ok || already, already: already, credit: d.credit || 0, streak: d.streak_days || 0, raw: r };
    });
  },

  tasks: function (ck, eid) {
    if (!ck || !eid) return Promise.resolve({ ok: false, needKey: true, list: [] });
    var url = BASE + '/v2/enterprises/' + encodeURIComponent(eid) + '/managedagent/scheduled-tasks?page=1&pageSize=20';
    return wbRequest({ rawUrl: url, headers: ['Accept: application/json', 'X-Api-Key: ' + ck], noauth: true })
      .then(function (r) {
        var d = bodyOf(r);
        return { ok: r.ok, needKey: false, list: d.taskSet || d.list || d.items || [], raw: r };
      });
  }
};

/* ---------------------------------------------------------------- UI */

var C = {
  bg: '#f4f5f7', card: '#ffffff', text: '#1c1c1e', sub: '#8a8a8e', line: '#e6e7ea',
  accent: '#2f6bff', soft: '#e8efff', ok: '#1a9f5a', warn: '#c9791f', danger: '#d23b3b', chip: '#eef0f3'
};

function ui(h) {
  function text(s, st) { return h('text', { style: st || {} }, [String(s == null ? '' : s)]); }
  function box(st, ch) { return h('div', { style: st || {} }, ch || []); }
  function row(st, ch) { return h('div', { style: Object.assign({ display: 'flex', flexDirection: 'row', alignItems: 'center' }, st || {}) }, ch || []); }
  function col(st, ch) { return h('div', { style: Object.assign({ display: 'flex', flexDirection: 'column' }, st || {}) }, ch || []); }
  function bind(n, fn) {
    if (!n || typeof n !== 'object' || !n.data) return;
    n.data.on = n.data.on || {};
    if (!n.data.on.click) n.data.on.click = fn;
    if (n.children) for (var i = 0; i < n.children.length; i++) bind(n.children[i], fn);
  }
  function tap(st, fn, ch) {
    ch = ch || [];
    for (var i = 0; i < ch.length; i++) bind(ch[i], fn);
    return h('div', { style: Object.assign({ display: 'flex', flexDirection: 'row', alignItems: 'center', justifyContent: 'center' }, st || {}), on: { click: fn } }, ch);
  }
  function btn(label, fn, st, off) {
    return tap(Object.assign({ height: 34, borderRadius: 8, backgroundColor: off ? '#c9ccd2' : C.accent, paddingLeft: 12, paddingRight: 12, marginTop: 8 }, st || {}),
      off ? function () {} : fn, [text(label, { fontSize: 15, color: '#fff' })]);
  }
  function card(ch, st) { return box(Object.assign({ backgroundColor: C.card, borderRadius: 10, padding: 10, marginBottom: 8 }, st || {}), ch); }
  function input(v, ph, on, st) {
    return h('input', {
      style: Object.assign({ height: 32, fontSize: 15, color: C.text, backgroundColor: '#fff', borderRadius: 8, paddingLeft: 8, paddingRight: 8, marginTop: 6 }, st || {}),
      attrs: { value: v, placeholder: ph },
      on: { input: function (e) { on(e && e.value !== undefined ? e.value : (e && e.target ? e.target.value : '')); } }
    });
  }
  function image(src, st) { return h('image', { style: Object.assign({ width: 100, height: 100 }, st || {}), attrs: { src: src } }); }
  function topbar(title, left, onLeft, right) {
    return row({ width: '100%', height: 34, justifyContent: 'space-between' }, [
      left ? tap({ height: 30, paddingRight: 8, justifyContent: 'flex-start' }, onLeft, [text(left, { fontSize: 14, color: C.sub })]) : box({ width: 1 }),
      text(title, { fontSize: 18, color: C.text }),
      row({}, right || [])
    ]);
  }
  return { text: text, box: box, row: row, col: col, tap: tap, btn: btn, card: card, input: input, image: image, topbar: topbar };
}

/* ---------------------------------------------------------------- 页面：入口 */

var IndexPage = {
  data: function () { return { msg: '正在检查登录态…' }; },
  mounted: function () {
    var self = this;
    loadAuth().then(function () {
      if (isAuthed()) $falcon.navTo('home', {});
      else { self.msg = '未登录'; $falcon.navTo('login', {}); }
    });
  },
  render: function (h) {
    var u = ui(h);
    return u.box({ width: '100%', height: '100%', backgroundColor: C.bg, display: 'flex', alignItems: 'center', justifyContent: 'center' }, [
      u.text(this.msg, { fontSize: 14, color: C.sub })
    ]);
  }
};

/* ---------------------------------------------------------------- 页面：登录 */

var LoginPage = {
  data: function () {
    return {
      tab: 'qr', phone: '', code: '', agree: true, busy: false, tip: '', tipColor: C.sub,
      countdown: 0, sessionState: '', sessionAlias: '', qrImage: '', userCode: '',
      pollInterval: 2000, pollToken: null, cdToken: null
    };
  },
  mounted: function () {
    var self = this;
    try { this.$page.$npage.setSupportBack(false); } catch (e) {}
    sGet('wb_phone').then(function (v) { if (v) self.phone = v; });
    this.startDevice();
  },
  beforeDestroy: function () { this.stopPoll(); if (this.cdToken) clearInterval(this.cdToken); },
  methods: {
    setTip: function (s, c) { this.tip = s || ''; this.tipColor = c || C.sub; },
    stopPoll: function () { if (this.pollToken) { clearInterval(this.pollToken); this.pollToken = null; } },

    switchTab: function (t) {
      if (this.tab === t) return;
      this.tab = t;
      this.setTip('');
      this.stopPoll();
      this.sessionState = '';
      this.qrImage = '';
      this.userCode = '';
      if (t === 'qr') this.startDevice();
    },

    startDevice: function () {
      var self = this;
      this.qrImage = ''; this.userCode = '';
      this.setTip('正在获取登录码…');
      API.deviceAuthorize().then(function (r) {
        if (!r.userCode) {
          var st = (r.raw && (r.raw.status || r.raw.error)) || '网络异常';
          self.setTip('登录码获取失败：' + st, C.danger);
          return;
        }
        self.userCode = r.userCode;
        var scheme = 'weixin://dl/business/?appid=' + MINI_APPID +
          '&path=' + encodeURIComponent('subpackages/login/h5-auth/index') +
          '&query=' + encodeURIComponent('user_code=' + r.userCode);
        self.qrImage = 'https://api.qrserver.com/v1/create-qr-code/?size=280x280&margin=0&data=' + encodeURIComponent(scheme);
        self.pollInterval = r.pollInterval || 2000;
        self.setTip('用手机微信扫码，按提示确认登录');
        self.beginPoll(r.expiresIn || 600);
      }, function () { self.setTip('网络异常，点「刷新登录码」重试', C.danger); });
    },

    beginPoll: function (exp) {
      var self = this;
      this.stopPoll();
      var deadline = Date.now() + (exp || 600) * 1000, busy = false;
      this.pollToken = setInterval(function () {
        if (busy) return;
        if (Date.now() > deadline) {
          self.stopPoll();
          self.setTip('登录码已过期，请点「刷新」', C.warn);
          return;
        }
        busy = true;
        API.deviceStatus().then(function (r) {
          busy = false;
          var st = r.status || '', d = r.data || {};
          if (st === 'no_cookie') {
            self.stopPoll();
            self.setTip('设备读不到登录 Cookie，请改用「手机验证码」', C.danger);
            return;
          }
          if (st === 'pending') return;
          if (st === 'scanned' || st === 'confirmed') { self.setTip('已扫码，请在手机上确认'); return; }
          if (d.access_token || d.token || d.ticket) {
            self.stopPoll();
            self.setTip('已确认，正在登录…');
            API.applyDeviceResult(d, '').then(function (x) {
              if (x.ok) { self.setTip('登录成功', C.ok); $falcon.navTo('home', {}); }
              else self.setTip('已确认，但未换到登录态（待取证）', C.warn);
            });
            return;
          }
          if (st && st !== 'pending') self.setTip('状态：' + st, C.warn);
        }, function () { busy = false; });
      }, this.pollInterval || 2000);
    },

    ensureSession: function (alias) {
      var self = this;
      if (this.sessionState && this.sessionAlias === alias) return Promise.resolve(this.sessionState);
      this.sessionState = ''; this.sessionAlias = '';
      return API.authStart(alias).then(function (r) {
        if (!r.sessionState) {
          self.setTip('登录会话创建失败' + (r.raw && r.raw.status ? '（HTTP ' + r.raw.status + '）' : ''), C.danger);
          return '';
        }
        self.sessionState = r.sessionState;
        self.sessionAlias = alias;
        return r.sessionState;
      });
    },

    sendSms: function () {
      var self = this;
      if (this.busy || this.countdown > 0) return;
      if (!/^1\d{10}$/.test(this.phone)) { this.setTip('请输入 11 位手机号', C.danger); return; }
      this.busy = true; this.setTip('正在发送验证码…');
      this.ensureSession('phone').then(function (ss) {
        if (!ss) { self.busy = false; return; }
        return API.sendSms(ss, self.phone).then(function (r) {
          self.busy = false;
          if (r.captcha) { self.setTip('需要图形验证码，笔上无法完成，请改用扫码', C.danger); return; }
          if (!r.ok || (r.status && r.status !== 'ok' && r.status !== 'cooldown')) {
            var e = (r.raw && r.raw.json) || {};
            self.setTip('发送失败：' + (e.error_description || e.error || r.status || '未知'), C.danger);
            return;
          }
          self.setTip(r.status === 'cooldown' ? '验证码已发送过，请稍候' : '验证码已发送', C.ok);
          self.startCountdown(60);
        });
      });
    },

    startCountdown: function (n) {
      var self = this;
      this.countdown = n;
      if (this.cdToken) clearInterval(this.cdToken);
      this.cdToken = setInterval(function () {
        self.countdown -= 1;
        if (self.countdown <= 0) { clearInterval(self.cdToken); self.cdToken = null; }
      }, 1000);
    },

    doLogin: function () {
      var self = this;
      if (this.busy) return;
      if (!this.agree) { this.setTip('请先勾选同意服务协议', C.danger); return; }
      if (!/^1\d{10}$/.test(this.phone)) { this.setTip('请输入 11 位手机号', C.danger); return; }
      if (!/^\d{4,8}$/.test(this.code)) { this.setTip('请输入短信验证码', C.danger); return; }
      this.busy = true; this.setTip('正在登录…');
      sSet('wb_phone', this.phone);
      this.ensureSession('phone').then(function (ss) {
        if (!ss) { self.busy = false; return; }
        return API.verifyPhone(ss, self.phone, self.code).then(function (r) {
          if (r.status === 'ready_to_login' && r.ticket) {
            return API.finalize(r.ticket, ss).then(function (x) {
              self.busy = false;
              if (x.ok) { self.setTip('登录成功', C.ok); $falcon.navTo('home', {}); }
              else self.setTip('换取登录态失败', C.danger);
            });
          }
          self.busy = false;
          if (r.status === 'oneid_required') self.setTip('该账号需要 OneID 授权，请改用扫码', C.warn);
          else if (r.status === 'confirm_bind') self.setTip('该手机号需绑定确认，请先用网页登录一次', C.warn);
          else {
            var e = (r.raw && r.raw.json) || {};
            self.setTip('登录失败：' + (e.error_description || e.error || r.status || '验证码错误'), C.danger);
          }
        });
      });
    },

    renderPhone: function (u) {
      var self = this;
      return u.col({ width: '100%' }, [
        u.text('手机号', { fontSize: 11, color: C.sub }),
        u.input(this.phone, '11 位手机号', function (v) { self.phone = v; }, { height: 30, fontSize: 13, marginTop: 3 }),
        u.text('验证码', { fontSize: 11, color: C.sub, marginTop: 6 }),
        u.row({ width: '100%' }, [
          u.box({ flex: 1 }, [u.input(this.code, '短信验证码', function (v) { self.code = v; }, { height: 30, fontSize: 13, marginTop: 3 })]),
          u.tap({ height: 30, marginTop: 3, marginLeft: 6, paddingLeft: 8, paddingRight: 8, borderRadius: 8, backgroundColor: this.countdown > 0 ? '#dfe2e7' : C.soft },
            function () { self.sendSms(); },
            [u.text(this.countdown > 0 ? (this.countdown + 's') : '获取验证码', { fontSize: 11, color: this.countdown > 0 ? C.sub : C.accent })])
        ]),
        u.btn('登录', function () { self.doLogin(); }, { height: 30, marginTop: 8 }, this.busy)
      ]);
    },

    renderQr: function (u) {
      var self = this;
      return u.col({ width: '100%', alignItems: 'center' }, [
        u.box({ width: 132, height: 132, backgroundColor: '#fff', borderRadius: 10, alignItems: 'center', justifyContent: 'center' },
          this.qrImage ? [u.image(this.qrImage, { width: 124, height: 124 })] : [u.text('登录码加载中…', { fontSize: 11, color: C.sub })]),
        u.text('手机微信扫一扫，确认登录', { fontSize: 10, color: C.sub, marginTop: 4 }),
        this.userCode ? u.text('登录码 ' + this.userCode, { fontSize: 10, color: C.accent, marginTop: 2 }) : u.box({ height: 1 }),
        u.tap({ marginTop: 4, paddingLeft: 10, paddingRight: 10, height: 24, borderRadius: 12, backgroundColor: C.soft },
          function () { self.startDevice(); }, [u.text('刷新登录码', { fontSize: 11, color: C.accent })])
      ]);
    }
  },

  render: function (h) {
    var u = ui(h), self = this;
    return u.box({ width: '100%', height: '100%', backgroundColor: C.bg, display: 'flex', flexDirection: 'row', padding: 8 }, [
      u.card([this.tab === 'phone' ? this.renderPhone(u) : this.renderQr(u)],
        { width: 196, height: '100%', marginBottom: 0, alignItems: 'center', justifyContent: 'center' }),
      u.col({ flex: 1, height: '100%', marginLeft: 10 }, [
        u.text('WorkBuddy', { fontSize: 20, color: C.text }),
        u.text('笔上独立登录 · 不依赖电脑', { fontSize: 10, color: C.sub, marginTop: 1 }),
        u.row({ marginTop: 6, width: '100%' }, [
          u.tap({ flex: 1, height: 26, borderRadius: 13, backgroundColor: this.tab === 'qr' ? C.accent : C.chip },
            function () { self.switchTab('qr'); }, [u.text('手机扫码', { fontSize: 11, color: this.tab === 'qr' ? '#fff' : C.sub })]),
          u.tap({ flex: 1, height: 26, borderRadius: 13, backgroundColor: this.tab === 'phone' ? C.accent : C.chip, marginLeft: 6 },
            function () { self.switchTab('phone'); }, [u.text('手机验证码', { fontSize: 11, color: this.tab === 'phone' ? '#fff' : C.sub })])
        ]),
        this.tip ? u.text(this.tip, { fontSize: 11, color: this.tipColor, marginTop: 6 }) : u.box({ height: 1 }),
        u.box({ flex: 1 }),
        u.row({ marginTop: 4, alignItems: 'flex-start' }, [
          u.tap({ width: 18, height: 18, borderRadius: 4, backgroundColor: this.agree ? C.accent : '#fff', alignItems: 'center', justifyContent: 'center' },
            function () { self.agree = !self.agree; }, [u.text(this.agree ? '✓' : '', { fontSize: 11, color: '#fff' })]),
          u.text('已阅读并同意《用户服务协议》与《隐私政策》', { fontSize: 10, color: C.sub, marginLeft: 5, width: 230 })
        ]),
        u.text('v' + VER + ' · 接口未取证部分会显式报错', { fontSize: 9, color: '#b0b3b8', marginTop: 3 })
      ])
    ]);
  }
};

/* ---------------------------------------------------------------- 页面：首页 */

var HomePage = {
  data: function () { return { loading: true, sessions: [], credits: null, err: '', user: null }; },
  mounted: function () { try { this.$page.$npage.setSupportBack(false); } catch (e) {} this.refresh(); },
  methods: {
    go: function (p) { $falcon.navTo(p, {}); },
    refresh: function () {
      var self = this;
      this.loading = true; this.err = '';
      loadAuth().then(function () {
        if (!isAuthed()) { $falcon.navTo('login', {}); return; }
        return API.userInfo().then(function (u) { self.user = u || null; }, function () {})
          .then(function () { return API.credits().then(function (c) { self.credits = c; }, function () {}); })
          .then(function () { return API.sessions().then(function (l) { self.sessions = l || []; }, function (e) { self.err = '会话接口待取证：' + strOf(e && e.message || e).slice(0, 60); }); })
          .then(function () { self.loading = false; });
      });
    },
    checkin: function () {
      var self = this;
      API.checkin().then(function (r) {
        if (r.ok) {
          var b = (self.credits && self.credits.balance) || 0;
          self.credits = { balance: r.already ? b : b + (r.credit || 0), checkedIn: true, streak: r.streak || 0 };
          self.err = '';
        } else {
          self.err = '签到失败：' + strOf((r.raw && (r.raw.json || r.raw.text)) || '').slice(0, 60);
        }
      }, function () { self.err = '签到请求失败'; });
    }
  },
  render: function (h) {
    var u = ui(h), self = this;
    var bal = this.credits && this.credits.balance !== undefined ? this.credits.balance : '--';
    var signed = this.credits && this.credits.checkedIn;
    return u.box({ width: '100%', height: '100%', backgroundColor: C.bg, display: 'flex', flexDirection: 'column', padding: 8 }, [
      u.row({ width: '100%', height: 30, justifyContent: 'space-between' }, [
        u.text('WorkBuddy', { fontSize: 19, color: C.text }),
        u.row({}, [
          u.tap({ height: 24, paddingLeft: 9, paddingRight: 9, borderRadius: 12, backgroundColor: C.soft },
            function () { self.go('me'); }, [u.text('积分 ' + bal, { fontSize: 11, color: C.accent })]),
          u.tap({ height: 24, paddingLeft: 9, paddingRight: 9, borderRadius: 12, backgroundColor: C.chip, marginLeft: 5 },
            function () { self.refresh(); }, [u.text('刷新', { fontSize: 11, color: C.sub })])
        ])
      ]),
      signed ? u.box({ height: 1 }) : u.tap({ width: '100%', height: 30, borderRadius: 8, backgroundColor: '#fff3e0', marginTop: 4 },
        function () { self.checkin(); }, [u.text('今日未签到 · 点击领取积分', { fontSize: 12, color: C.warn })]),
      u.row({ marginTop: 6, width: '100%' }, [
        u.tap({ flex: 1, height: 50, borderRadius: 9, backgroundColor: C.card }, function () { self.go('chat'); },
          [u.col({ alignItems: 'center' }, [u.text('对话', { fontSize: 14, color: C.text }), u.text('发消息 · 切模型', { fontSize: 10, color: C.sub, marginTop: 2 })])]),
        u.tap({ flex: 1, height: 50, borderRadius: 9, backgroundColor: C.card, marginLeft: 8 }, function () { self.go('tasks'); },
          [u.col({ alignItems: 'center' }, [u.text('云端任务', { fontSize: 14, color: C.text }), u.text('定时任务 · 结果', { fontSize: 10, color: C.sub, marginTop: 2 })])])
      ]),
      u.row({ marginTop: 8, width: '100%', justifyContent: 'space-between' }, [
        u.text('最近会话', { fontSize: 14, color: C.text }),
        u.tap({}, function () { self.go('me'); }, [u.text('我的', { fontSize: 11, color: C.sub })])
      ]),
      this.err ? u.text(this.err, { fontSize: 10, color: C.warn, marginTop: 2 }) : u.box({ height: 1 }),
      u.box({ flex: 1, width: '100%', marginTop: 4 }, [
        this.loading ? u.text('加载中…', { fontSize: 12, color: C.sub, paddingTop: 12 }) :
          (this.sessions.length === 0 ?
            u.col({ alignItems: 'center', paddingTop: 14 }, [
              u.text('还没有会话', { fontSize: 12, color: C.sub }),
              u.text('点「对话」发第一条消息', { fontSize: 10, color: '#b0b3b8', marginTop: 3 })
            ]) :
            u.col({ width: '100%' }, this.sessions.slice(0, 20).map(function (s, i) {
              var title = s.title || s.name || s.summary || ('会话 ' + (i + 1));
              var sub = s.last_message || s.updated_at || s.updatedAt || '';
              return u.tap({ width: '100%', backgroundColor: C.card, borderRadius: 8, marginBottom: 5, padding: 8, justifyContent: 'flex-start' },
                function () { globalThis.__WB_CID = s.id || s.session_id || s.conversation_id || ''; self.go('chat'); },
                [u.col({ alignItems: 'flex-start' }, [
                  u.text(title, { fontSize: 13, color: C.text }),
                  u.text(strOf(sub).slice(0, 36), { fontSize: 10, color: C.sub, marginTop: 1 })
                ])]);
            })))
      ])
    ]);
  }
};

/* ---------------------------------------------------------------- 页面：对话 */

var ChatPage = {
  data: function () {
    return { msgs: [], draft: '', sending: false, model: '', models: [], cid: '', tip: '', prevDraft: '' };
  },
  mounted: function () {
    var self = this;
    this.cid = globalThis.__WB_CID || '';
    globalThis.__WB_CID = '';
    storeGet('wb_draft').then(function (v) { self.draft = v || ''; });
    storeGet('wb_model').then(function (v) { self.model = v || ''; });
    loadAuth().then(function () { if (!isAuthed()) $falcon.navTo('login', {}); });
    API.models().then(function (list) {
      self.models = (list || []).map(function (m) {
        return typeof m === 'string' ? { id: m, name: m } : { id: m.id || m.model || m.name, name: m.name || m.title || m.id || '' };
      }).filter(function (m) { return !!m.id; });
    }, function () {});
    API.messages(this.cid).then(function (l) { if (l && l.length) self.msgs = l; }, function () {});
  },
  methods: {
    back: function () { $falcon.navTo('home', {}); },
    setDraft: function (v) { this.draft = v; storeSet('wb_draft', v); },
    pickModel: function () {
      if (!this.models.length) { this.tip = '模型列表未取到，可在「我的」填默认模型'; return; }
      var idx = 0, i;
      for (i = 0; i < this.models.length; i++) if (this.models[i].id === this.model) idx = i;
      var n = this.models[(idx + 1) % this.models.length];
      this.model = n.id;
      storeSet('wb_model', n.id);
      this.tip = '已切换：' + (n.name || n.id);
    },
    enhance: function () {
      var t = (this.draft || '').trim();
      if (!t) { this.tip = '先输入内容'; return; }
      this.prevDraft = this.draft;
      this.setDraft('背景：我在词典笔上处理这件事。\n目标：' + t + '\n约束：回答简短、分点，不超过 200 字。\n输出格式：先给结论，再给 1-3 条要点。');
      this.tip = '已增强（可撤销）';
    },
    undo: function () {
      if (!this.prevDraft) { this.tip = '没有可撤销的增强'; return; }
      this.setDraft(this.prevDraft);
      this.prevDraft = '';
      this.tip = '已撤销';
    },
    send: function () {
      var self = this, txt = (this.draft || '').trim();
      if (!txt) { this.tip = '请输入内容'; return; }
      if (this.sending) return;
      this.sending = true; this.tip = '正在思考…';
      this.msgs.push({ role: 'user', text: txt });
      this.setDraft('');
      var t0 = Date.now();
      API.sendMessage(this.cid, this.model, txt).then(function (r) {
        self.sending = false;
        if (r.cid) self.cid = r.cid;
        if (r.ok && r.reply) {
          self.msgs.push({ role: 'assistant', text: r.reply });
          self.tip = '用时 ' + Math.round((Date.now() - t0) / 1000) + 's';
        } else {
          var raw = (r.raw && (r.raw.text || r.raw.json)) || '';
          self.msgs.push({ role: 'assistant', text: '（未取到回复）' + strOf(raw).slice(0, 140) });
          self.tip = '接口未返回可识别内容（未取证）';
        }
      }, function () {
        self.sending = false;
        self.msgs.push({ role: 'assistant', text: '（网络失败，可重试）' });
        self.tip = '网络请求失败';
      });
    }
  },
  render: function (h) {
    var u = ui(h), self = this, list = this.msgs.slice().reverse();
    return u.box({ width: '100%', height: '100%', backgroundColor: C.bg, display: 'flex', flexDirection: 'column', padding: 8 }, [
      u.topbar('对话', '返回', function () { self.back(); }, [
        u.tap({ height: 24, paddingLeft: 9, paddingRight: 9, borderRadius: 12, backgroundColor: C.soft },
          function () { self.pickModel(); }, [u.text('模型 ' + (self.model || '默认').slice(0, 12), { fontSize: 10, color: C.accent })])
      ]),
      this.tip ? u.text(this.tip, { fontSize: 10, color: C.sub, marginTop: 1 }) : u.box({ height: 1 }),
      h('scroller', { style: { flex: 1, width: '100%', marginTop: 4 } }, [
        u.col({ width: '100%' }, list.map(function (m) {
          var mine = m.role === 'user';
          return u.box({ width: '100%', marginBottom: 6, display: 'flex', flexDirection: 'row', justifyContent: mine ? 'flex-end' : 'flex-start' }, [
            u.box({ maxWidth: '84%', backgroundColor: mine ? C.accent : C.card, borderRadius: 9, padding: 7 },
              [u.text(m.text, { fontSize: 12, lineHeight: 18, color: mine ? '#fff' : C.text })])
          ]);
        }))
      ]),
      u.box({ width: '100%', height: 84, backgroundColor: C.card, borderRadius: 9, padding: 6, marginTop: 4 }, [
        h('textarea', {
          style: { width: '100%', height: 40, fontSize: 12, lineHeight: 16, color: C.text },
          attrs: { value: this.draft, placeholder: '输入消息…' },
          on: { input: function (e) { self.setDraft(e && e.value !== undefined ? e.value : (e && e.target ? e.target.value : '')); } }
        }),
        u.row({ width: '100%', justifyContent: 'space-between', marginTop: 2 }, [
          u.row({}, [
            u.tap({ height: 26, paddingLeft: 8, paddingRight: 8, borderRadius: 13, backgroundColor: C.chip },
              function () { self.enhance(); }, [u.text('✨ 增强', { fontSize: 11, color: C.sub })]),
            u.tap({ height: 26, paddingLeft: 8, paddingRight: 8, borderRadius: 13, backgroundColor: C.chip, marginLeft: 5 },
              function () { self.undo(); }, [u.text('撤销', { fontSize: 11, color: C.sub })])
          ]),
          u.tap({ height: 26, paddingLeft: 14, paddingRight: 14, borderRadius: 13, backgroundColor: self.sending ? '#c9ccd2' : C.accent },
            function () { self.send(); }, [u.text(self.sending ? '发送中' : '发送', { fontSize: 12, color: '#fff' })])
        ])
      ])
    ]);
  }
};

/* ---------------------------------------------------------------- 页面：任务 */

var TasksPage = {
  data: function () { return { loading: false, list: [], needKey: false, err: '', raw: '' }; },
  mounted: function () { this.load(); },
  methods: {
    back: function () { $falcon.navTo('home', {}); },
    load: function () {
      var self = this;
      this.loading = true; this.err = '';
      Promise.all([storeGet('wb_ck'), storeGet('wb_eid')]).then(function (v) {
        return API.tasks(v[0], v[1]).then(function (r) {
          self.loading = false;
          self.needKey = !!r.needKey;
          self.list = r.list || [];
          if (!r.ok && !r.needKey) {
            var e = (r.raw && (r.raw.json || r.raw.text)) || '';
            self.err = '任务接口失败：' + strOf(e).slice(0, 90);
            self.raw = strOf(e).slice(0, 240);
          }
        }, function () { self.loading = false; self.err = '网络失败'; });
      });
    }
  },
  render: function (h) {
    var u = ui(h), self = this;
    return u.box({ width: '100%', height: '100%', backgroundColor: C.bg, display: 'flex', flexDirection: 'column', padding: 8 }, [
      u.topbar('云端任务', '返回', function () { self.back(); }, [
        u.tap({ height: 24, paddingLeft: 9, paddingRight: 9, borderRadius: 12, backgroundColor: C.chip },
          function () { self.load(); }, [u.text('刷新', { fontSize: 11, color: C.sub })])
      ]),
      this.needKey ? u.card([
        u.text('需要配置 API Key', { fontSize: 14, color: C.text }),
        u.text('云端任务走官方 OpenAPI：个人 ck_ Key + 企业 ID。到「我的 → 接口配置」填好后回来刷新。', { fontSize: 11, color: C.sub, lineHeight: 16, marginTop: 3 }),
        u.text('workbuddy.cn/profile/keys', { fontSize: 10, color: C.accent, marginTop: 3 })
      ]) : u.box({ height: 1 }),
      this.err ? u.text(this.err, { fontSize: 10, color: C.danger }) : u.box({ height: 1 }),
      u.box({ flex: 1, width: '100%', marginTop: 4 }, [
        this.loading ? u.text('加载中…', { fontSize: 12, color: C.sub, paddingTop: 10 }) :
          (this.list.length === 0 ? u.text('暂无任务', { fontSize: 12, color: C.sub, paddingTop: 10 }) :
            u.col({ width: '100%' }, this.list.map(function (t, i) {
              var name = t.name || t.taskName || t.title || ('任务 ' + (i + 1));
              return u.card([
                u.row({ width: '100%', justifyContent: 'space-between' }, [
                  u.text(name, { fontSize: 13, color: C.text }),
                  u.text(strOf(t.status || t.state || ''), { fontSize: 10, color: C.sub })
                ]),
                u.text('下次执行：' + strOf(t.nextRunTime || t.next_run_time || t.cron || ''), { fontSize: 10, color: C.sub, marginTop: 2 })
              ]);
            })))
      ]),
      this.raw ? u.text(this.raw, { fontSize: 9, color: '#b0b3b8' }) : u.box({ height: 1 })
    ]);
  }
};

/* ---------------------------------------------------------------- 页面：我的 */

var MePage = {
  data: function () { return { credits: null, ck: '', eid: '', user: null, tip: '' }; },
  mounted: function () {
    var self = this;
    Promise.all([storeGet('wb_ck'), storeGet('wb_eid')]).then(function (v) { self.ck = v[0] || ''; self.eid = v[1] || ''; });
    API.userInfo().then(function (u) { self.user = u || null; }, function () {});
    API.credits().then(function (c) { self.credits = c; }, function () {});
  },
  methods: {
    back: function () { $falcon.navTo('home', {}); },
    saveKeys: function () {
      var self = this;
      Promise.all([storeSet('wb_ck', this.ck.trim()), storeSet('wb_eid', this.eid.trim())]).then(function () { self.tip = '已保存'; });
    },
    checkin: function () {
      var self = this;
      API.checkin().then(function (r) {
        self.tip = r.ok ? (r.already ? '今日已签到' : ('签到成功 +' + r.credit)) : '签到失败（接口待取证）';
        API.credits().then(function (c) { self.credits = c; }, function () {});
      }, function () { self.tip = '签到请求失败'; });
    },
    logs: function () { return DBG.get('wb_log') || '（空）'; },
    logout: function () {
      clearAuth().then(function () { return storeClear('wb_'); }).then(function () {
        MEM = {};
        $falcon.navTo('login', {});
      });
    }
  },
  render: function (h) {
    var u = ui(h), self = this;
    var name = (this.user && (this.user.nickname || this.user.name || this.user.email)) || '已登录';
    var bal = this.credits && this.credits.balance !== undefined ? this.credits.balance : '--';
    var signed = this.credits && this.credits.checkedIn;
    return u.box({ width: '100%', height: '100%', backgroundColor: C.bg, display: 'flex', flexDirection: 'column', padding: 8 }, [
      u.topbar('我的', '返回', function () { self.back(); }, []),
      h('scroller', { style: { flex: 1, width: '100%' } }, [
        u.col({ width: '100%' }, [
          u.card([u.text(name, { fontSize: 15, color: C.text }), u.text('个人版 · 笔上独立登录', { fontSize: 10, color: C.sub, marginTop: 2 })]),
          u.card([
            u.row({ width: '100%', justifyContent: 'space-between' }, [
              u.col({ alignItems: 'flex-start' }, [u.text('积分', { fontSize: 11, color: C.sub }), u.text(strOf(bal), { fontSize: 24, color: C.text })]),
              u.col({ alignItems: 'flex-end' }, [
                u.text(signed ? '今日已签到' : '今日未签到', { fontSize: 11, color: signed ? C.ok : C.warn }),
                u.text('连续 ' + ((self.credits && self.credits.streak) || 0) + ' 天', { fontSize: 10, color: C.sub, marginTop: 2 })
              ])
            ]),
            u.btn(signed ? '今日已签到' : '立即签到', function () { self.checkin(); }, { backgroundColor: signed ? '#c9ccd2' : C.accent }, signed)
          ]),
          u.card([
            u.text('接口配置（可选）', { fontSize: 13, color: C.text }),
            u.text('云端任务：个人 ck_ Key + 企业 ID', { fontSize: 10, color: C.sub, marginTop: 2 }),
            u.input(this.ck, 'ck_xxx.yyy', function (v) { self.ck = v; }, { marginTop: 6 }),
            u.input(this.eid, 'enterpriseId', function (v) { self.eid = v; }, { marginTop: 5 }),
            u.btn('保存', function () { self.saveKeys(); }, { height: 30 })
          ]),
          u.card([u.text('诊断日志', { fontSize: 13, color: C.text }), u.text(this.logs(), { fontSize: 9, color: C.sub, lineHeight: 14, marginTop: 3 })]),
          u.btn('退出登录', function () { self.logout(); }, { backgroundColor: C.danger }),
          u.box({ height: 14 })
        ])
      ]),
      this.tip ? u.text(this.tip, { fontSize: 10, color: C.ok }) : u.box({ height: 1 })
    ]);
  }
};

/* ---------------------------------------------------------------- 装配 */

var PAGES = { index: IndexPage, login: LoginPage, home: HomePage, chat: ChatPage, tasks: TasksPage, me: MePage };

class BasePage extends $falcon.Page {
  constructor() { super(); }
  onLoad(o) { try { super.onLoad(o); } catch (e) {} this.options = o; }
  onShow() { try { super.onShow(); } catch (e) {} if (this.$root && this.$root.onShow) this.$root.onShow(); }
}

class App extends $falcon.App {
  constructor() { super(); }
  onLaunch(o) {
    super.onLaunch(o);
    try { $falcon.useDefaultBasePageClass(BasePage); } catch (e) {}
  }
  onShow() { super.onShow(); }
  onHide() { super.onHide(); }
  onDestroy() { super.onDestroy(); }
}

App.meta = {
  name: '笔上WorkBuddy',
  version: VER,
  pages: {
    index: 'pages/index/index.vue',
    login: 'pages/login/login.vue',
    home: 'pages/home/home.vue',
    chat: 'pages/chat/chat.vue',
    tasks: 'pages/tasks/tasks.vue',
    me: 'pages/me/me.vue'
  }
};

$falcon.__AppClazz = App;
$falcon.__pages = PAGES;
$falcon.__loadModuleDefault = function (file) {
  var k = String(file || '').replace(/^.*\//, '').replace(/\.(vue|js)$/, '').replace(/^-+/, '');
  return PAGES[k] || PAGES.index || null;
};

globalThis.__WBPEN = { PAGES: PAGES, API: API, AUTH: AUTH, wbRequest: wbRequest, storeGet: storeGet, storeSet: storeSet, storeClear: storeClear };
