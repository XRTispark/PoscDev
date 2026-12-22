/* ============================================================================
 * 笔上 WorkBuddy —— S6P/CVI 词典笔上的 WorkBuddy 客户端
 * ----------------------------------------------------------------------------
 * 纯明文 JS 单文件包（single-js-bundle），不依赖 qjsc / 原生库 / 电脑端。
 * 设备运行时：QuickJS 20200705，视口 960x400，无 canvas / 无 WebSocket / 无流式。
 *
 * 登录：腾讯 OneID 网页登录接口（www.workbuddy.cn/login/signin/*）
 *   - 手机验证码：GET  /signin/phone/login  → POST /signin/phone/sms
 *                  → POST /signin/phone/verify → GET /signin/finalize?response_type=token
 *   - 手机扫码：  GET  /signin/wechat/login → 显示 qrcode_url → 轮询 GET /signin/verify
 * 业务：网页会话 Cookie 直连 www.workbuddy.cn，聊天显式 stream:false。
 *
 * 端点在 §API 里集中定义；标 [待取证] 的路径需要真机/账号抓包后替换。
 * ========================================================================== */

var VER = '0.1.0';
var BASE = globalThis.__WB_BASE || 'https://www.workbuddy.cn';
var AUTH_BASE = BASE + '/auth-v2/realms/copilot';
var MINI_APPID = 'wx907c65e5e107ddcf';
var LOG_PREFIX = '[WB] ';

/* ---------------------------------------------------------------- 工具 */

function wbLog(msg) {
  try { console.warn(LOG_PREFIX + msg); } catch (e) {}
  try {
    var arr = JSON.parse(DBG.get('wb_log') || '[]');
    arr.push(new Date().toISOString().slice(11, 19) + ' ' + String(msg).slice(0, 300));
    while (arr.length > 40) arr.shift();
    DBG.set('wb_log', JSON.stringify(arr));
  } catch (e) {}
}

function bytesToStr(res) {
  if (res === null || res === undefined) return '';
  if (typeof res === 'string') return res;
  if (typeof res === 'object' && res.result !== undefined) return bytesToStr(res.result);
  if (typeof res === 'object' && res.data !== undefined &&
      (typeof res.data === 'string' || Object.prototype.toString.call(res.data) === '[object Array]')) {
    return bytesToStr(res.data);
  }
  try {
    var u8 = new Uint8Array(res), out = '', i = 0;
    while (i < u8.length) {
      var b = u8[i];
      if (b < 0x80) { out += String.fromCharCode(b); i += 1; }
      else if (b < 0xE0) { out += String.fromCharCode(((b & 0x1F) << 6) | (u8[i + 1] & 0x3F)); i += 2; }
      else if (b < 0xF0) { out += String.fromCharCode(((b & 0x0F) << 12) | ((u8[i + 1] & 0x3F) << 6) | (u8[i + 2] & 0x3F)); i += 3; }
      else {
        var cp = ((b & 0x07) << 18) | ((u8[i + 1] & 0x3F) << 12) | ((u8[i + 2] & 0x3F) << 6) | (u8[i + 3] & 0x3F);
        cp -= 0x10000;
        out += String.fromCharCode(0xD800 + (cp >> 10), 0xDC00 + (cp & 0x3FF));
        i += 4;
      }
    }
    return out;
  } catch (e) { return ''; }
}

function tryJson(s) {
  if (!s) return null;
  try { return JSON.parse(s); } catch (e) { return null; }
}

function strOf(v) {
  if (v === null || v === undefined) return '';
  if (typeof v === 'string') return v;
  try { return JSON.stringify(v); } catch (e) { return String(v); }
}

function nowSec() { return Math.floor(Date.now() / 1000); }

function randState() {
  var s = '';
  var abc = 'abcdefghijklmnopqrstuvwxyz0123456789';
  for (var i = 0; i < 16; i++) s += abc.charAt(Math.floor(Math.random() * abc.length));
  return s;
}

/* ---------------------------------------------------------------- 存储 */

var MEM = {};

var DBG = {
  get: function (k) {
    try { return MEM[k] !== undefined ? MEM[k] : ''; } catch (e) { return ''; }
  },
  set: function (k, v) { MEM[k] = String(v); }
};

function storageGet(k) {
  return new Promise(function (resolve) {
    try {
      if (!($falcon && $falcon.jsapi && $falcon.jsapi.storage)) { resolve(DBG.get(k)); return; }
      $falcon.jsapi.storage.getStorage({ key: k }).then(function (r) {
        var v = r && r.data !== undefined && r.data !== null ? String(r.data) : '';
        if (v !== '') MEM[k] = v;
        resolve(v !== '' ? v : DBG.get(k));
      }, function () { resolve(DBG.get(k)); });
    } catch (e) { resolve(DBG.get(k)); }
  });
}

function storageSet(k, v) {
  v = String(v);
  MEM[k] = v;
  return new Promise(function (resolve) {
    try {
      if (!($falcon && $falcon.jsapi && $falcon.jsapi.storage)) { resolve(false); return; }
      $falcon.jsapi.storage.setStorage({ key: k, data: v }).then(function () { resolve(true); }, function () { resolve(false); });
    } catch (e) { resolve(false); }
  });
}

/* 长值分片：单值 > 6KB 时切成 k#0..n */
function storeGet(k) {
  return storageGet(k).then(function (head) {
    if (!head) return '';
    if (head.indexOf('chunked:') !== 0) return head;
    var n = parseInt(head.slice(8), 10) || 0, parts = [];
    var p = Promise.resolve();
    for (var i = 0; i < n; i++) {
      (function (idx) {
        p = p.then(function () { return storageGet(k + '#' + idx); }).then(function (s) { parts.push(s); });
      })(i);
    }
    return p.then(function () { return parts.join(''); });
  });
}

function storeSet(k, v) {
  v = String(v);
  if (v.length <= 6144) {
    storageSet(k, '');
    return storageSet(k, v);
  }
  var parts = [], CH = 4096;
  for (var i = 0; i < v.length; i += CH) parts.push(v.slice(i, i + CH));
  var p = storageSet(k, '');
  for (var j = 0; j < parts.length; j++) {
    (function (idx) { p = p.then(function () { return storageSet(k + '#' + idx, parts[idx]); }); })(j);
  }
  return p.then(function () { return storageSet(k, 'chunked:' + parts.length); });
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

function saveAuth() {
  return storeSet('wb_auth', JSON.stringify(AUTH));
}

function isAuthed() {
  if (!AUTH.token && !AUTH.cookie) return false;
  if (AUTH.exp && nowSec() > AUTH.exp - 60) return false;
  return true;
}

function clearAuth() {
  AUTH.token = ''; AUTH.refresh = ''; AUTH.exp = 0; AUTH.cookie = ''; AUTH.enterpriseId = ''; AUTH.phone = '';
  return storeSet('wb_auth', '');
}

/* ---------------------------------------------------------------- HTTP */

function headerList(extra) {
  var h = ['Accept: application/json', 'Content-Type: application/json'];
  if (AUTH.cookie) h.push('Cookie: ' + AUTH.cookie);
  else if (AUTH.token) h.push('Authorization: Bearer ' + AUTH.token);
  if (extra) for (var i = 0; i < extra.length; i++) h.push(extra[i]);
  return h;
}

function parseSetCookie(res) {
  try {
    var hs = res && res.headers;
    if (!hs) return '';
    var raw = hs['set-cookie'] || hs['Set-Cookie'];
    if (!raw) return '';
    if (Object.prototype.toString.call(raw) === '[object Array]') raw = raw.join(',');
    var out = [];
    var arr = String(raw).split(/,(?=\s*[A-Za-z0-9_\-]+=)/);
    for (var i = 0; i < arr.length; i++) {
      var first = arr[i].split(';')[0].trim();
      if (first.indexOf('=') > 0) out.push(first);
    }
    return out.join('; ');
  } catch (e) { return ''; }
}

/* opt: { path, method, body, headers, timeout, rawUrl, auth } → Promise<{ok,status,json,text,res}> */
function wbRequest(opt) {
  var url = opt.rawUrl || ((opt.auth ? AUTH_BASE : BASE) + opt.path);
  var method = opt.method || 'GET';
  var params = {
    url: url,
    method: method,
    headers: opt.headers || headerList(null),
    timeout: opt.timeout || 15
  };
  if (opt.body !== undefined && method !== 'GET') params.data = JSON.stringify(opt.body);
  wbLog(method + ' ' + (opt.path || url));
  return new Promise(function (resolve) {
    var done = false;
    function finish(v) { if (!done) { done = true; resolve(v); } }
    try {
      $falcon.jsapi.http.request(params).then(function (res) {
        var txt = bytesToStr(res);
        var sc = res && (res.statusCode || res.status);
        var j = tryJson(txt);
        var ck = parseSetCookie(res);
        if (ck) { AUTH.cookie = AUTH.cookie ? (AUTH.cookie + '; ' + ck) : ck; saveAuth(); }
        finish({ ok: !sc || (sc >= 200 && sc < 400), status: sc || 0, json: j, text: txt, res: res });
      }, function (err) {
        wbLog('请求失败 ' + strOf(err).slice(0, 160));
        finish({ ok: false, status: 0, json: null, text: '', error: strOf(err) });
      });
    } catch (e) {
      wbLog('请求异常 ' + strOf(e).slice(0, 160));
      finish({ ok: false, status: 0, json: null, text: '', error: strOf(e) });
    }
  });
}

/* ---------------------------------------------------------------- API */

var CALLBACK = BASE + '/login/signin-callback';

var API = {
  /* ---------- 登录 ---------- */

  /* alias: 'phone' | 'wechat' */
  authStart: function (alias) {
    var q = '?platform=web&redirect_uri=' + encodeURIComponent(CALLBACK) + '&state=' + randState();
    return wbRequest({ path: '/signin/' + alias + '/login' + q, auth: true }).then(function (r) {
      var d = (r.json && (r.json.data || r.json)) || {};
      return {
        ok: r.ok,
        sessionState: d.session_state || '',
        qrcodeUrl: d.qrcode_url || '',
        authUrl: d.auth_url || '',
        raw: r
      };
    });
  },

  /* 设备码登录（桌面端同款）：返回 user_code，手机用微信小程序确认，笔轮询状态 */
  deviceAuthorize: function () {
    return wbRequest({ path: '/signin/device-auth/authorize', method: 'POST', body: {}, auth: true }).then(function (r) {
      var d = (r.json && (r.json.data || r.json)) || {};
      wbLog('device-auth user_code=' + (d.user_code ? 'ok' : 'none') + ' cookie=' + (AUTH.cookie ? 'yes' : 'no'));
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
    if (!AUTH.cookie) return Promise.resolve({ ok: false, status: 'no_cookie', data: {}, raw: null });
    return wbRequest({ path: '/signin/device-auth/status', method: 'POST', body: {}, auth: true }).then(function (r) {
      var d = (r.json && (r.json.data || r.json)) || {};
      return { ok: r.ok, status: d.status || '', data: d, raw: r };
    });
  },

  sendSms: function (sessionState, phone) {
    return wbRequest({
      path: '/signin/phone/sms',
      method: 'POST',
      auth: true,
      body: { session_state: sessionState, phone: phone }
    }).then(function (r) {
      var d = (r.json && (r.json.data || r.json)) || {};
      return { ok: r.ok, status: d.status || '', captcha: d.status === 'captcha_required', raw: r };
    });
  },

  verifyPhone: function (sessionState, phone, code, ticket) {
    var body = { session_state: sessionState, phone: phone, sms_code: code };
    if (ticket) body.ticket = ticket;
    return wbRequest({
      path: '/signin/phone/verify',
      method: 'POST',
      auth: true,
      body: body
    }).then(function (r) {
      var d = (r.json && (r.json.data || r.json)) || {};
      return { ok: r.ok, status: d.status || '', ticket: d.ticket || '', raw: r };
    });
  },

  /* 扫码轮询：type=wechat；服务端在手机完成授权后回 ready_to_login */
  verifyPoll: function (sessionState, type, code) {
    var q = '?session_state=' + encodeURIComponent(sessionState) + '&type=' + encodeURIComponent(type || 'wechat');
    if (code) q += '&code=' + encodeURIComponent(code);
    return wbRequest({ path: '/signin/verify' + q, auth: true }).then(function (r) {
      var d = (r.json && (r.json.data || r.json)) || {};
      return { ok: r.ok, status: d.status || '', ticket: d.ticket || '', raw: r };
    });
  },

  finalize: function (ticket, sessionState) {
    var q = '?ticket=' + encodeURIComponent(ticket) + '&response_type=token&session_state=' + encodeURIComponent(sessionState);
    return wbRequest({ path: '/signin/finalize' + q, auth: true }).then(function (r) {
      var d = (r.json && (r.json.data || r.json)) || {};
      if (d.access_token) {
        AUTH.token = d.access_token;
        AUTH.refresh = d.refresh_token || '';
        AUTH.exp = d.expires_in ? nowSec() + Number(d.expires_in) : 0;
        AUTH.enterpriseId = d.enterprise_id || '';
        return saveAuth().then(function () { return { ok: true, raw: r }; });
      }
      return { ok: false, status: d.status || '', raw: r };
    });
  },

  userInfo: function () {
    return wbRequest({ path: '/api/v2/auth/userinfo' }).then(function (r) {
      return (r.json && (r.json.data || r.json)) || {};
    });
  },

  /* ---------- 业务 [待取证] ---------- */

  sessions: function () {
    return wbRequest({ path: '/api/v2/conversation/list?page=1&pageSize=20' }).then(function (r) {
      var d = (r.json && (r.json.data || r.json)) || {};
      return d.list || d.items || d.conversations || d.sessionSet || [];
    });
  },

  models: function () {
    return wbRequest({ path: '/api/v2/models' }).then(function (r) {
      var d = (r.json && (r.json.data || r.json)) || {};
      return d.list || d.models || d.items || [];
    });
  },

  sendMessage: function (conversationId, model, text) {
    return wbRequest({
      path: '/api/v2/engines/chat/infer',
      method: 'POST',
      timeout: 60,
      body: {
        stream: false,
        model: model || '',
        conversation_id: conversationId || '',
        messages: [{ role: 'user', content: text }]
      }
    }).then(function (r) {
      var d = (r.json && (r.json.data || r.json)) || {};
      var reply = '';
      if (typeof d === 'string') reply = d;
      else if (d.content) reply = strOf(d.content);
      else if (d.answer) reply = strOf(d.answer);
      else if (d.text) reply = strOf(d.text);
      else if (d.message && d.message.content) reply = strOf(d.message.content);
      else if (d.choices && d.choices[0] && d.choices[0].message) reply = strOf(d.choices[0].message.content);
      else if (d.result && d.result.content) reply = strOf(d.result.content);
      if (!reply && r.text && !r.json) reply = r.text;
      return { ok: r.ok && !!reply, reply: reply, cid: d.conversation_id || conversationId || '', raw: r };
    });
  },

  credits: function () {
    var paths = ['/billing/meter/balance', '/billing/meter/credit', '/billing/meter/summary'];
    var i = 0;
    function next() {
      if (i >= paths.length) return Promise.resolve(null);
      var p = paths[i++];
      return wbRequest({ path: p }).then(function (r) {
        var d = (r.json && (r.json.data || r.json)) || {};
        if (r.ok && (d.balance !== undefined || d.credit !== undefined || d.total !== undefined)) {
          return {
            balance: d.balance !== undefined ? d.balance : (d.credit !== undefined ? d.credit : d.total),
            checkedIn: !!(d.checked_in || d.checkedIn || d.today_checked),
            streak: d.streak_days || d.streak || 0
          };
        }
        return next();
      });
    }
    return next();
  },

  checkinStatus: function () {
    return wbRequest({ path: '/v2/billing/meter/checkin-activity-status', method: 'POST', body: {} }).then(function (r) {
      var d = (r.json && (r.json.data || r.json)) || {};
      return { ok: r.ok, checkedIn: !!(d.checked_in || d.checkedIn || d.today_checked), streak: d.streak_days || 0, raw: r };
    });
  },

  checkin: function () {
    return wbRequest({ path: '/billing/meter/daily-checkin', method: 'POST', body: {} }).then(function (r) {
      var d = (r.json && (r.json.data || r.json)) || {};
      return { ok: r.ok, credit: d.credit || 0, streak: d.streak_days || 0, raw: r };
    });
  },

  /* 云端任务：官方 OpenAPI（个人 ck_ Key，需要 enterpriseId） */
  tasks: function (ckKey, enterpriseId) {
    if (!ckKey || !enterpriseId) return Promise.resolve({ ok: false, needKey: true, list: [] });
    var url = BASE + '/v2/enterprises/' + encodeURIComponent(enterpriseId) +
      '/managedagent/scheduled-tasks?page=1&pageSize=20';
    return wbRequest({
      rawUrl: url,
      headers: ['Accept: application/json', 'X-Api-Key: ' + ckKey]
    }).then(function (r) {
      var d = (r.json && (r.json.data || r.json)) || {};
      return { ok: r.ok, needKey: false, list: d.taskSet || d.list || d.items || [], raw: r };
    });
  }
};

/* ---------------------------------------------------------------- UI 基础 */

var C = {
  bg: '#f4f5f7', card: '#ffffff', text: '#1c1c1e', sub: '#8a8a8e',
  line: '#e6e7ea', accent: '#2f6bff', accentSoft: '#e8efff',
  ok: '#1a9f5a', warn: '#c9791f', danger: '#d23b3b', chip: '#eef0f3'
};

function ui(h) {
  function text(s, st) { return h('text', { style: st || {} }, [String(s === null || s === undefined ? '' : s)]); }
  function box(st, children) { return h('div', { style: st || {} }, children || []); }
  function row(st, children) { return h('div', { style: Object.assign({ display: 'flex', flexDirection: 'row', alignItems: 'center' }, st || {}) }, children || []); }
  function col(st, children) { return h('div', { style: Object.assign({ display: 'flex', flexDirection: 'column' }, st || {}) }, children || []); }
  // 设备点击不冒泡：把 click 递归绑到所有子节点，保证点在文字上也能触发
  function bindClick(vnode, fn) {
    if (!vnode || typeof vnode !== 'object' || !vnode.data) return;
    vnode.data.on = vnode.data.on || {};
    if (!vnode.data.on.click) vnode.data.on.click = fn;
    var ch = vnode.children;
    if (ch && ch.length) for (var i = 0; i < ch.length; i++) bindClick(ch[i], fn);
  }
  function tap(st, onTap, children) {
    var kids = children || [];
    for (var i = 0; i < kids.length; i++) bindClick(kids[i], onTap);
    return h('div', { style: Object.assign({ display: 'flex', flexDirection: 'row', alignItems: 'center', justifyContent: 'center' }, st || {}), on: { click: onTap } }, kids);
  }
  function btn(label, onTap, st, disabled) {
    return tap(Object.assign({
      height: 34, borderRadius: 8, backgroundColor: disabled ? '#c9ccd2' : C.accent,
      paddingLeft: 12, paddingRight: 12, marginTop: 8
    }, st || {}), disabled ? function () {} : onTap, [text(label, { fontSize: 15, color: '#ffffff' })]);
  }
  function image(src, st) {
    return h('image', { style: Object.assign({ width: 100, height: 100 }, st || {}), attrs: { src: src } });
  }
  function card(children, st) {
    return box(Object.assign({ backgroundColor: C.card, borderRadius: 10, padding: 10, marginBottom: 8 }, st || {}), children);
  }
  function divider(st) { return box(Object.assign({ height: 1, backgroundColor: C.line, width: '100%', marginTop: 6, marginBottom: 6 }, st || {})); }
  function input(value, placeholder, onInput, st) {
    return h('input', {
      style: Object.assign({
        height: 32, fontSize: 15, color: C.text, backgroundColor: '#fff',
        borderRadius: 8, paddingLeft: 8, paddingRight: 8, marginTop: 6
      }, st || {}),
      attrs: { value: value, placeholder: placeholder },
      on: { input: function (e) { onInput(e && e.value !== undefined ? e.value : (e && e.target ? e.target.value : '')); } }
    });
  }
  function topbar(title, leftLabel, onLeft, rightNodes) {
    var left = leftLabel ? tap({ height: 30, paddingRight: 8, justifyContent: 'flex-start' }, onLeft, [text(leftLabel, { fontSize: 14, color: C.sub })]) : box({ width: 1 });
    return row({ width: '100%', height: 34, justifyContent: 'space-between' }, [
      left,
      text(title, { fontSize: 18, color: C.text }),
      row({}, rightNodes || [])
    ]);
  }
  return { text: text, box: box, row: row, col: col, tap: tap, btn: btn, card: card, divider: divider, input: input, topbar: topbar };
}

/* ---------------------------------------------------------------- 页面：入口 */

var IndexPage = {
  data: function () { return { msg: '正在检查登录态…' }; },
  mounted: function () { this.boot(); },
  methods: {
    boot: function () {
      var self = this;
      loadAuth().then(function () {
        if (isAuthed()) $falcon.navTo('home', {});
        else $falcon.navTo('login', {});
      });
    }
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
      tab: 'qr',               // qr（设备码扫码） | phone
      phone: '',
      code: '',
      agree: true,
      busy: false,
      tip: '',
      tipColor: C.sub,
      countdown: 0,
      sessionState: '',
      sessionAlias: '',
      qrImage: '',
      userCode: '',
      pollInterval: 2000,
      authUrl: '',
      pollToken: null,
      phase: 'idle'            // idle | waiting | redeeming
    };
  },
  mounted: function () {
    var self = this;
    try { this.$page.$npage.setSupportBack(false); } catch (e) {}
    storeGet('wb_phone').then(function (v) { if (v) self.phone = v; });
    this.startDevice();
  },
  beforeDestroy: function () { this.stopPoll(); },
  methods: {
    setTip: function (s, c) { this.tip = s || ''; this.tipColor = c || C.sub; },

    switchTab: function (tab) {
      if (this.tab === tab) return;
      this.tab = tab;
      this.setTip('');
      this.stopPoll();
      this.sessionState = '';
      this.qrImage = '';
      this.userCode = '';
      if (tab === 'qr') this.startDevice();
    },

    ensureSession: function (alias) {
      var self = this;
      if (this.sessionState && this.sessionAlias === alias) return Promise.resolve(this.sessionState);
      this.sessionState = '';
      this.sessionAlias = '';
      return API.authStart(alias).then(function (r) {
        if (!r.sessionState) {
          self.setTip('登录会话创建失败' + (r.raw && r.raw.status ? '（HTTP ' + r.raw.status + '）' : ''), C.danger);
          return '';
        }
        self.sessionState = r.sessionState;
        self.sessionAlias = alias;
        self.authUrl = r.authUrl || '';
        return r.sessionState;
      });
    },

    sendSms: function () {
      var self = this;
      if (this.busy || this.countdown > 0) return;
      if (!/^1\d{10}$/.test(this.phone)) { this.setTip('请输入 11 位手机号', C.danger); return; }
      this.busy = true;
      this.setTip('正在发送验证码…');
      this.ensureSession('phone').then(function (ss) {
        if (!ss) { self.busy = false; return; }
        return API.sendSms(ss, self.phone).then(function (r) {
          self.busy = false;
          if (r.captcha) {
            self.setTip('需要图形验证码，笔上无法完成。请改用扫码登录或网页端登录。', C.danger);
            return;
          }
          if (!r.ok || (r.status && r.status !== 'ok' && r.status !== 'cooldown')) {
            var e = (r.raw && r.raw.json) || {};
            self.setTip('发送失败：' + (e.error_description || e.error || r.status || '未知错误'), C.danger);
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
      var tok = setInterval(function () {
        self.countdown -= 1;
        if (self.countdown <= 0) clearInterval(tok);
      }, 1000);
    },

    doLogin: function () {
      var self = this;
      if (this.busy) return;
      if (!this.agree) { this.setTip('请先勾选同意服务协议', C.danger); return; }
      if (!/^1\d{10}$/.test(this.phone)) { this.setTip('请输入 11 位手机号', C.danger); return; }
      if (!/^\d{4,8}$/.test(this.code)) { this.setTip('请输入短信验证码', C.danger); return; }
      this.busy = true;
      this.setTip('正在登录…');
      storeSet('wb_phone', this.phone);
      this.ensureSession('phone').then(function (ss) {
        if (!ss) { self.busy = false; return; }
        return API.verifyPhone(ss, self.phone, self.code).then(function (r) {
          if (r.status === 'ready_to_login' && r.ticket) return self.finishLogin(r.ticket, ss);
          if (r.status === 'confirm_bind') {
            self.busy = false;
            self.setTip('该手机号需要绑定确认，请在网页端完成一次登录', C.warn);
            return;
          }
          if (r.status === 'oneid_required') {
            self.busy = false;
            self.setTip('该账号需要 OneID 授权，请改用扫码登录', C.warn);
            return;
          }
          var e = (r.raw && r.raw.json) || {};
          self.busy = false;
          self.setTip('登录失败：' + (e.error_description || e.error || r.status || '验证码错误'), C.danger);
        });
      });
    },

    finishLogin: function (ticket, ss) {
      var self = this;
      return API.finalize(ticket, ss).then(function (r) {
        self.busy = false;
        if (!r.ok) {
          var e = (r.raw && r.raw.json) || {};
          self.setTip('换取登录态失败：' + (e.error_description || e.error || '未知错误'), C.danger);
          return;
        }
        self.stopPoll();
        self.setTip('登录成功', C.ok);
        $falcon.navTo('home', {});
      });
    },

    /* 设备码登录：笔只拿 user_code，手机微信确认，无需浏览器接收 OAuth 回调 */
    startDevice: function () {
      var self = this;
      this.phase = 'waiting';
      this.qrImage = '';
      this.userCode = '';
      this.setTip('正在获取登录码…');
      API.deviceAuthorize().then(function (r) {
        if (!r.userCode) {
          var st = (r.raw && (r.raw.status || r.raw.error)) || '网络异常';
          self.setTip('登录码获取失败：' + st, C.danger);
          self.phase = 'idle';
          return;
        }
        self.userCode = r.userCode;
        var scheme = 'weixin://dl/business/?appid=' + MINI_APPID +
          '&path=' + encodeURIComponent('subpackages/login/h5-auth/index') +
          '&query=' + encodeURIComponent('user_code=' + r.userCode);
        self.authUrl = scheme;
        self.qrImage = 'https://api.qrserver.com/v1/create-qr-code/?size=280x280&margin=0&data=' + encodeURIComponent(scheme);
        self.pollInterval = (r.pollInterval || 2000);
        self.setTip('用手机微信扫码，按提示确认登录');
        self.beginPoll(r.expiresIn || 600);
      });
    },

    beginPoll: function (expiresIn) {
      var self = this;
      this.stopPoll();
      var deadline = Date.now() + (expiresIn || 600) * 1000, busy = false;
      this.pollToken = setInterval(function () {
        if (busy) return;
        if (Date.now() > deadline) {
          self.stopPoll();
          self.setTip('登录码已过期，请点「刷新」', C.warn);
          self.phase = 'idle';
          return;
        }
        busy = true;
        API.deviceStatus().then(function (r) {
          busy = false;
          var st = r.status || '', d = r.data || {};
          if (st === 'no_cookie') {
            self.stopPoll();
            self.setTip('设备读不到登录 Cookie，无法完成扫码登录，请改用「手机验证码」', C.danger);
            return;
          }
          if (st === 'pending') return;
          if (st === 'scanned' || st === 'confirmed') { self.setTip('已扫码，请在手机上确认'); return; }
          if (d.access_token || d.token) {
            self.stopPoll();
            AUTH.token = d.access_token || d.token;
            AUTH.refresh = d.refresh_token || '';
            AUTH.exp = d.expires_in ? nowSec() + Number(d.expires_in) : 0;
            AUTH.enterpriseId = d.enterprise_id || AUTH.enterpriseId;
            saveAuth().then(function () {
              self.phase = 'idle';
              self.setTip('登录成功', C.ok);
              $falcon.navTo('home', {});
            });
            return;
          }
          if (d.ticket) { self.stopPoll(); self.finishLogin(d.ticket, d.session_state || ''); return; }
          if (st && st !== 'pending') self.setTip('状态：' + st + '（登录结果待取证）', C.warn);
        });
      }, this.pollInterval || 2000);
    },

    stopPoll: function () {
      if (this.pollToken) { clearInterval(this.pollToken); this.pollToken = null; }
    },

    openAuthUrl: function () {
      if (this.authUrl) this.setTip('如果二维码无法显示，可在手机浏览器打开授权链接', C.warn);
    },

    renderPhone: function (u) {
      var self = this;
      return u.col({ width: '100%' }, [
        u.text('手机号', { fontSize: 13, color: C.sub }),
        u.input(this.phone, '11 位手机号', function (v) { self.phone = v; }, {}),
        u.text('验证码', { fontSize: 13, color: C.sub, marginTop: 10 }),
        u.row({ width: '100%' }, [
          u.box({ flex: 1 }, [
            u.input(this.code, '短信验证码', function (v) { self.code = v; }, { marginTop: 6 })
          ]),
          u.tap({
            height: 32, marginTop: 6, marginLeft: 8, paddingLeft: 10, paddingRight: 10,
            borderRadius: 8, backgroundColor: this.countdown > 0 ? '#dfe2e7' : C.accentSoft
          }, function () { self.sendSms(); }, [
            u.text(this.countdown > 0 ? (this.countdown + 's') : '获取验证码', {
              fontSize: 13, color: this.countdown > 0 ? C.sub : C.accent
            })
          ])
        ]),
        u.btn('登录', function () { self.doLogin(); }, {}, this.busy)
      ]);
    },

    renderQr: function (u) {
      var self = this;
      return u.col({ width: '100%', alignItems: 'center' }, [
        u.box({
          width: 190, height: 190, backgroundColor: '#fff', borderRadius: 10,
          alignItems: 'center', justifyContent: 'center', marginTop: 4
        }, this.qrImage ? [
          u.image(this.qrImage, { width: 178, height: 178 })
        ] : [u.text('登录码加载中…', { fontSize: 13, color: C.sub })]),
        u.text('手机微信扫一扫，确认登录', { fontSize: 13, color: C.sub, marginTop: 8 }),
        this.userCode ? u.text('登录码：' + this.userCode, { fontSize: 11, color: C.accent, marginTop: 4 }) : u.box({ height: 1 }),
        u.row({ marginTop: 8 }, [
          u.tap({ paddingLeft: 12, paddingRight: 12, height: 30, borderRadius: 15, backgroundColor: C.accentSoft },
            function () { self.startDevice(); }, [u.text('刷新登录码', { fontSize: 13, color: C.accent })]),
          u.tap({ paddingLeft: 12, paddingRight: 12, height: 30, borderRadius: 15, backgroundColor: C.chip, marginLeft: 8 },
            function () { self.setTip('也可在手机微信打开 WorkBuddy 小程序完成确认', C.sub); },
            [u.text('扫不了？', { fontSize: 13, color: C.sub })])
        ])
      ]);
    },

    render: function (h) {
      var u = ui(h), self = this;
      return u.box({ width: '100%', height: '100%', backgroundColor: C.bg, display: 'flex', flexDirection: 'column', padding: 12 }, [
        u.text('WorkBuddy', { fontSize: 24, color: C.text, marginTop: 8 }),
        u.text('笔上独立登录 · 不依赖电脑', { fontSize: 12, color: C.sub, marginTop: 4 }),
        u.row({ marginTop: 12, width: '100%' }, [
          u.tap({ flex: 1, height: 30, borderRadius: 15, backgroundColor: this.tab === 'qr' ? C.accent : C.chip },
            function () { self.switchTab('qr'); },
            [u.text('手机扫码', { fontSize: 13, color: this.tab === 'qr' ? '#fff' : C.sub })]),
          u.tap({ flex: 1, height: 30, borderRadius: 15, backgroundColor: this.tab === 'phone' ? C.accent : C.chip, marginLeft: 8 },
            function () { self.switchTab('phone'); },
            [u.text('手机验证码', { fontSize: 13, color: this.tab === 'phone' ? '#fff' : C.sub })])
        ]),
        u.card([this.tab === 'phone' ? this.renderPhone(u) : this.renderQr(u)], { marginTop: 12 }),
        this.tip ? u.text(this.tip, { fontSize: 12, color: this.tipColor, marginTop: 6 }) : u.box({ height: 1 }),
        u.row({ marginTop: 8, alignItems: 'flex-start' }, [
          u.tap({ width: 22, height: 22, borderRadius: 4, backgroundColor: this.agree ? C.accent : '#fff', alignItems: 'center', justifyContent: 'center' },
            function () { self.agree = !self.agree; },
            [u.text(this.agree ? '✓' : '', { fontSize: 14, color: '#fff' })]),
          u.text('已阅读并同意《用户服务协议》与《隐私政策》', { fontSize: 11, color: C.sub, marginLeft: 6, width: 210 })
        ]),
        u.box({ flex: 1 }),
        u.text('接口未取证部分会显式报错，不会静默失败', { fontSize: 10, color: '#b0b3b8' })
      ]);
    }
  }
};

/* ---------------------------------------------------------------- 页面：首页 */

var HomePage = {
  data: function () {
    return { loading: true, sessions: [], credits: null, err: '', user: null };
  },
  mounted: function () { this.refresh(); },
  methods: {
    refresh: function () {
      var self = this;
      this.loading = true;
      this.err = '';
      loadAuth().then(function () {
        if (!isAuthed()) { $falcon.navTo('login', {}); return; }
        self.$page.$npage.setSupportBack(false);
        return API.userInfo().then(function (u) {
          self.user = u || null;
        }).then(function () {
          return API.credits();
        }).then(function (c) {
          self.credits = c;
        }).then(function () {
          return API.sessions();
        }).then(function (list) {
          self.sessions = list || [];
          self.loading = false;
        }, function (e) {
          self.loading = false;
          self.err = '数据加载失败：' + strOf(e).slice(0, 80);
        });
      });
    },
    go: function (p) { $falcon.navTo(p, {}); },
    checkin: function () {
      var self = this;
      API.checkin().then(function (r) {
        if (r.ok) {
          self.err = '';
          self.credits = { balance: ((self.credits && self.credits.balance) || 0) + (r.credit || 0), checkedIn: true, streak: r.streak || 0 };
          self.$page.showToast ? self.$page.showToast('签到成功 +' + (r.credit || 0)) : null;
        } else {
          self.err = '签到失败：' + strOf((r.raw && (r.raw.json || r.raw.text)) || '').slice(0, 80);
        }
      });
    },
    logout: function () { clearAuth().then(function () { $falcon.navTo('login', {}); }); }
  },
  render: function (h) {
    var u = ui(h), self = this;
    var balance = this.credits && this.credits.balance !== undefined ? this.credits.balance : '--';
    var signed = this.credits && this.credits.checkedIn;
    return u.box({ width: '100%', height: '100%', backgroundColor: C.bg, display: 'flex', flexDirection: 'column', padding: 10 }, [
      u.row({ width: '100%', height: 32, justifyContent: 'space-between' }, [
        u.text('WorkBuddy', { fontSize: 20, color: C.text }),
        u.row({}, [
          u.tap({ height: 26, paddingLeft: 10, paddingRight: 10, borderRadius: 13, backgroundColor: C.accentSoft },
            function () { self.go('me'); }, [u.text('积分 ' + balance, { fontSize: 12, color: C.accent })]),
          u.tap({ height: 26, paddingLeft: 10, paddingRight: 10, borderRadius: 13, backgroundColor: C.chip, marginLeft: 6 },
            function () { self.refresh(); }, [u.text('刷新', { fontSize: 12, color: C.sub })])
        ])
      ]),

      signed ? u.box({ height: 1 }) : u.tap({
        width: '100%', height: 34, borderRadius: 8, backgroundColor: '#fff3e0', marginTop: 6
      }, function () { self.checkin(); }, [
        u.text('今日未签到 · 点击领取积分', { fontSize: 13, color: C.warn })
      ]),

      u.row({ marginTop: 8, width: '100%' }, [
        u.tap({ flex: 1, height: 56, borderRadius: 10, backgroundColor: C.card },
          function () { self.go('chat'); }, [
          u.col({ alignItems: 'center' }, [
            u.text('对话', { fontSize: 15, color: C.text }),
            u.text('发消息 · 切模型', { fontSize: 11, color: C.sub, marginTop: 3 })
          ])
        ]),
        u.tap({ flex: 1, height: 56, borderRadius: 10, backgroundColor: C.card, marginLeft: 8 },
          function () { self.go('tasks'); }, [
          u.col({ alignItems: 'center' }, [
            u.text('云端任务', { fontSize: 15, color: C.text }),
            u.text('定时任务 · 执行结果', { fontSize: 11, color: C.sub, marginTop: 3 })
          ])
        ])
      ]),

      u.row({ marginTop: 10, width: '100%', justifyContent: 'space-between' }, [
        u.text('最近会话', { fontSize: 15, color: C.text }),
        u.tap({}, function () { self.refresh(); }, [u.text('刷新', { fontSize: 12, color: C.sub })])
      ]),

      this.err ? u.text(this.err, { fontSize: 11, color: C.danger, marginTop: 4 }) : u.box({ height: 1 }),

      u.box({ flex: 1, width: '100%', marginTop: 6 }, [
        this.loading ? u.text('加载中…', { fontSize: 13, color: C.sub, paddingTop: 16 }) :
          (this.sessions.length === 0 ?
            u.col({ alignItems: 'center', paddingTop: 20 }, [
              u.text('还没有会话', { fontSize: 13, color: C.sub }),
              u.text('点上方「对话」发第一条消息', { fontSize: 11, color: '#b0b3b8', marginTop: 4 }),
              u.text('（会话列表接口待取证，失败会显示在此）', { fontSize: 10, color: '#c3c6cb', marginTop: 10 })
            ]) :
            u.col({ width: '100%' }, this.sessions.slice(0, 20).map(function (s, i) {
              var title = s.title || s.name || s.summary || ('会话 ' + (i + 1));
              var sub = s.last_message || s.updated_at || s.updatedAt || '';
              return u.tap({ width: '100%', backgroundColor: C.card, borderRadius: 8, marginBottom: 6, padding: 10, justifyContent: 'flex-start' },
                function () { globalThis.__WB_CID = s.id || s.session_id || s.conversation_id || ''; self.go('chat'); }, [
                u.col({ alignItems: 'flex-start' }, [
                  u.text(title, { fontSize: 14, color: C.text }),
                  u.text(strOf(sub).slice(0, 40), { fontSize: 11, color: C.sub, marginTop: 2 })
                ])
              ]);
            })))
      ]),

      u.row({ width: '100%', height: 30, justifyContent: 'space-between' }, [
        u.tap({}, function () { self.go('me'); }, [u.text('我的', { fontSize: 12, color: C.sub })]),
        u.tap({}, function () { self.logout(); }, [u.text('退出登录', { fontSize: 12, color: C.sub })])
      ])
    ]);
  }
};

/* ---------------------------------------------------------------- 页面：对话 */

var ChatPage = {
  data: function () {
    return {
      msgs: [],
      draft: '',
      sending: false,
      model: '',
      models: [],
      cid: '',
      tip: '',
      lastReqId: ''
    };
  },
  mounted: function () {
    var self = this;
    this.cid = globalThis.__WB_CID || '';
    globalThis.__WB_CID = '';
    storeGet('wb_draft').then(function (v) { self.draft = v || ''; });
    storeGet('wb_model').then(function (v) { self.model = v || ''; });
    API.models().then(function (list) {
      self.models = (list || []).map(function (m) {
        return typeof m === 'string' ? { id: m, name: m } : { id: m.id || m.model || m.name, name: m.name || m.title || m.id || '' };
      }).filter(function (m) { return !!m.id; });
    }).catch(function () {});
    loadAuth().then(function () { if (!isAuthed()) $falcon.navTo('login', {}); });
  },
  methods: {
    setDraft: function (v) { this.draft = v; storeSet('wb_draft', v); },
    back: function () { $falcon.navTo('home', {}); },
    pickModel: function () {
      var self = this;
      if (!this.models.length) { this.tip = '模型列表未取到，可在「我的」里填写默认模型'; return; }
      var idx = 0;
      for (var i = 0; i < this.models.length; i++) if (this.models[i].id === this.model) idx = i;
      var next = this.models[(idx + 1) % this.models.length];
      this.model = next.id;
      storeSet('wb_model', next.id);
      this.tip = '已切换模型：' + (next.name || next.id);
    },
    enhance: function () {
      var t = (this.draft || '').trim();
      if (!t) { this.tip = '先输入内容再增强'; return; }
      // 本地模板增强（不消耗积分）：补全目标/约束/输出格式
      var out = '背景：我在词典笔上处理这件事。\n' +
        '目标：' + t + '\n' +
        '约束：回答简短、分点，不超过 200 字。\n' +
        '输出格式：先给结论，再给 1-3 条要点。';
      this.setDraft(out);
      this.tip = '已按本地模板增强，可继续编辑';
    },
    send: function () {
      var self = this, text = (this.draft || '').trim();
      if (!text) { this.tip = '请输入内容'; return; }
      if (this.sending) return;
      this.sending = true;
      this.tip = '正在思考…';
      this.msgs.push({ role: 'user', text: text });
      this.setDraft('');
      var t0 = Date.now();
      API.sendMessage(this.cid, this.model, text).then(function (r) {
        self.sending = false;
        if (r.cid) self.cid = r.cid;
        if (r.ok && r.reply) {
          self.msgs.push({ role: 'assistant', text: r.reply });
          self.tip = '用时 ' + Math.round((Date.now() - t0) / 1000) + 's';
        } else {
          var raw = (r.raw && (r.raw.text || r.raw.json)) || '';
          self.msgs.push({ role: 'assistant', text: '（未取到回复）' + strOf(raw).slice(0, 160) });
          self.tip = '接口未返回可识别内容，见下方原文';
        }
      });
    }
  },
  render: function (h) {
    var u = ui(h), self = this;
    var list = this.msgs.slice().reverse();
    return u.box({ width: '100%', height: '100%', backgroundColor: C.bg, display: 'flex', flexDirection: 'column', padding: 8 }, [
      u.topbar('对话', '返回', function () { self.back(); }, [
        u.tap({ height: 26, paddingLeft: 10, paddingRight: 10, borderRadius: 13, backgroundColor: C.accentSoft },
          function () { self.pickModel(); },
          [u.text('模型 ' + (self.model || '默认'), { fontSize: 11, color: C.accent })])
      ]),
      this.tip ? u.text(this.tip, { fontSize: 11, color: C.sub, marginTop: 2 }) : u.box({ height: 1 }),
      h('scroller', { style: { flex: 1, width: '100%', marginTop: 6 } }, [
        u.col({ width: '100%' }, list.map(function (m) {
          var mine = m.role === 'user';
          return u.box({
            width: '100%', marginBottom: 8, display: 'flex',
            flexDirection: 'row', justifyContent: mine ? 'flex-end' : 'flex-start'
          }, [
            u.box({
              maxWidth: '82%', backgroundColor: mine ? C.accent : C.card,
              borderRadius: 10, padding: 8
            }, [u.text(m.text, { fontSize: 13, lineHeight: 20, color: mine ? '#fff' : C.text })])
          ]);
        }))
      ]),
      u.box({ width: '100%', height: 92, backgroundColor: C.card, borderRadius: 10, padding: 8, marginTop: 6 }, [
        h('textarea', {
          style: { width: '100%', height: 44, fontSize: 13, lineHeight: 18, color: C.text },
          attrs: { value: this.draft, placeholder: '输入消息…' },
          on: { input: function (e) { self.setDraft(e && e.value !== undefined ? e.value : (e && e.target ? e.target.value : '')); } }
        }),
        u.row({ width: '100%', justifyContent: 'space-between', marginTop: 4 }, [
          u.tap({ height: 28, paddingLeft: 10, paddingRight: 10, borderRadius: 14, backgroundColor: C.chip },
            function () { self.enhance(); }, [u.text('✨ 增强', { fontSize: 12, color: C.sub })]),
          u.tap({
            height: 28, paddingLeft: 16, paddingRight: 16, borderRadius: 14,
            backgroundColor: self.sending ? '#c9ccd2' : C.accent
          }, function () { self.send(); }, [u.text(self.sending ? '发送中' : '发送', { fontSize: 13, color: '#fff' })])
        ])
      ])
    ]);
  }
};

/* ---------------------------------------------------------------- 页面：云端任务 */

var TasksPage = {
  data: function () { return { loading: false, list: [], needKey: false, err: '', raw: '' }; },
  mounted: function () { this.load(); },
  methods: {
    back: function () { $falcon.navTo('home', {}); },
    load: function () {
      var self = this;
      this.loading = true;
      this.err = '';
      Promise.all([storeGet('wb_ck'), storeGet('wb_eid')]).then(function (v) {
        return API.tasks(v[0], v[1]).then(function (r) {
          self.loading = false;
          self.needKey = !!r.needKey;
          self.list = r.list || [];
          if (!r.ok && !r.needKey) {
            var e = (r.raw && (r.raw.json || r.raw.text)) || '';
            self.err = '任务接口失败：' + strOf(e).slice(0, 100);
            self.raw = strOf(e).slice(0, 300);
          }
        });
      });
    }
  },
  render: function (h) {
    var u = ui(h), self = this;
    return u.box({ width: '100%', height: '100%', backgroundColor: C.bg, display: 'flex', flexDirection: 'column', padding: 8 }, [
      u.topbar('云端任务', '返回', function () { self.back(); }, [
        u.tap({ height: 26, paddingLeft: 10, paddingRight: 10, borderRadius: 13, backgroundColor: C.chip },
          function () { self.load(); }, [u.text('刷新', { fontSize: 12, color: C.sub })])
      ]),
      this.needKey ? u.card([
        u.text('需要配置 API Key', { fontSize: 15, color: C.text }),
        u.text('云端任务走官方 OpenAPI，需要个人 ck_ Key 与企业 ID。到「我的 → 接口配置」填写后回来刷新。', { fontSize: 12, color: C.sub, lineHeight: 18, marginTop: 4 }),
        u.text('网页端入口：workbuddy.cn/profile/keys', { fontSize: 11, color: C.accent, marginTop: 4 })
      ], { marginTop: 6 }) : u.box({ height: 1 }),
      this.err ? u.text(this.err, { fontSize: 11, color: C.danger, marginTop: 4 }) : u.box({ height: 1 }),
      u.box({ flex: 1, width: '100%', marginTop: 6 }, [
        this.loading ? u.text('加载中…', { fontSize: 13, color: C.sub, paddingTop: 12 }) :
          (this.list.length === 0 ?
            u.text('暂无任务', { fontSize: 13, color: C.sub, paddingTop: 12 }) :
            u.col({ width: '100%' }, this.list.map(function (t, i) {
              var name = t.name || t.taskName || t.title || ('任务 ' + (i + 1));
              var st = t.status || t.state || '';
              var next = t.nextRunTime || t.next_run_time || t.cron || '';
              return u.card([
                u.row({ width: '100%', justifyContent: 'space-between' }, [
                  u.text(name, { fontSize: 14, color: C.text }),
                  u.text(strOf(st), { fontSize: 11, color: C.sub })
                ]),
                u.text('下次执行：' + strOf(next), { fontSize: 11, color: C.sub, marginTop: 3 })
              ]);
            })))
      ]),
      this.raw ? u.text(this.raw, { fontSize: 10, color: '#b0b3b8' }) : u.box({ height: 1 })
    ]);
  }
};

/* ---------------------------------------------------------------- 页面：我的 */

var MePage = {
  data: function () {
    return { credits: null, ck: '', eid: '', user: null, tip: '', logs: '' };
  },
  mounted: function () {
    var self = this;
    Promise.all([storeGet('wb_ck'), storeGet('wb_eid'), storeGet('wb_log')]).then(function (v) {
      self.ck = v[0] || '';
      self.eid = v[1] || '';
      self.logs = v[2] || '';
    });
    API.userInfo().then(function (u) { self.user = u || null; }).catch(function () {});
    API.credits().then(function (c) { self.credits = c; }).catch(function () {});
  },
  methods: {
    back: function () { $falcon.navTo('home', {}); },
    saveKeys: function () {
      var self = this;
      Promise.all([storeSet('wb_ck', this.ck.trim()), storeSet('wb_eid', this.eid.trim())]).then(function () {
        self.tip = '已保存接口配置';
      });
    },
    checkin: function () {
      var self = this;
      API.checkin().then(function (r) {
        self.tip = r.ok ? ('签到成功 +' + r.credit) : '签到失败，见日志';
        self.refreshCredits();
      });
    },
    refreshCredits: function () {
      var self = this;
      API.credits().then(function (c) { self.credits = c; }).catch(function () {});
    },
    logout: function () {
      clearAuth().then(function () {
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
    var streak = this.credits && this.credits.streak ? this.credits.streak : 0;
    return u.box({ width: '100%', height: '100%', backgroundColor: C.bg, display: 'flex', flexDirection: 'column', padding: 8 }, [
      u.topbar('我的', '返回', function () { self.back(); }, []),
      h('scroller', { style: { flex: 1, width: '100%' } }, [
        u.col({ width: '100%' }, [
          u.card([
            u.text(name, { fontSize: 16, color: C.text }),
            u.text('个人版 · 笔上独立登录', { fontSize: 11, color: C.sub, marginTop: 3 })
          ]),
          u.card([
            u.row({ width: '100%', justifyContent: 'space-between' }, [
              u.col({ alignItems: 'flex-start' }, [
                u.text('积分', { fontSize: 12, color: C.sub }),
                u.text(strOf(bal), { fontSize: 26, color: C.text, marginTop: 2 })
              ]),
              u.col({ alignItems: 'flex-end' }, [
                u.text(signed ? '今日已签到' : '今日未签到', { fontSize: 12, color: signed ? C.ok : C.warn }),
                u.text('连续 ' + streak + ' 天', { fontSize: 11, color: C.sub, marginTop: 2 })
              ])
            ]),
            u.btn(signed ? '今日已签到' : '立即签到', function () { self.checkin(); }, { backgroundColor: signed ? '#c9ccd2' : C.accent }, signed)
          ]),
          u.card([
            u.text('接口配置（可选）', { fontSize: 14, color: C.text }),
            u.text('云端任务需要官方 OpenAPI：个人 ck_ Key + 企业 ID', { fontSize: 11, color: C.sub, marginTop: 3 }),
            u.text('API Key', { fontSize: 12, color: C.sub, marginTop: 8 }),
            u.input(this.ck, 'ck_xxx.yyy', function (v) { self.ck = v; }),
            u.text('企业 ID', { fontSize: 12, color: C.sub, marginTop: 6 }),
            u.input(this.eid, 'enterpriseId', function (v) { self.eid = v; }),
            u.btn('保存', function () { self.saveKeys(); }, { backgroundColor: C.accent })
          ]),
          u.card([
            u.text('诊断日志', { fontSize: 14, color: C.text }),
            u.text(this.logs || '（空）', { fontSize: 10, color: C.sub, lineHeight: 15, marginTop: 4 })
          ]),
          u.btn('退出登录', function () { self.logout(); }, { backgroundColor: C.danger }),
          u.box({ height: 20 })
        ])
      ]),
      this.tip ? u.text(this.tip, { fontSize: 11, color: C.ok }) : u.box({ height: 1 })
    ]);
  }
};

/* ---------------------------------------------------------------- 装配 */

var PAGES = {
  index: IndexPage,
  login: LoginPage,
  home: HomePage,
  chat: ChatPage,
  tasks: TasksPage,
  me: MePage
};

class BasePage extends $falcon.Page {
  constructor() { super(); }
  onLoad(options) {
    try { super.onLoad(options); } catch (e) {}
    this.options = options;
  }
  onShow() {
    try { super.onShow(); } catch (e) {}
    if (this.$root && this.$root.onShow) this.$root.onShow();
  }
}

class App extends $falcon.App {
  constructor() { super(); }
  onLaunch(options) {
    super.onLaunch(options);
    $falcon.useDefaultBasePageClass(BasePage);
  }
  onShow() { super.onShow(); }
  onHide() { super.onHide(); }
  onDestroy() { super.onDestroy(); }
}

App.meta = {
  pages: {
    index: 'pages/index/index.vue',
    login: 'pages/login/login.vue',
    home: 'pages/home/home.vue',
    chat: 'pages/chat/chat.vue',
    tasks: 'pages/tasks/tasks.vue',
    me: 'pages/me/me.vue'
  }
};
App.meta.name = '笔上WorkBuddy';
App.meta.version = VER;

$falcon.__AppClazz = App;
$falcon.__pages = PAGES;
$falcon.__loadModuleDefault = async function (fileName) {
  var key = String(fileName || '').replace(/^.*\//, '').replace(/\.(vue|js)$/, '');
  return PAGES[key] || null;
};

/* 供 node 侧测试（生产无副作用） */
globalThis.__WBPEN = { PAGES: PAGES, API: API, AUTH: AUTH, wbRequest: wbRequest, storeGet: storeGet, storeSet: storeSet };
