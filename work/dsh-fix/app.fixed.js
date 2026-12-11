/* ============================================================================
 * DSH端 —— 点读笔上的 DSH 客户端 v0.1.0
 * ============================================================================
 * 连接 PC 的 DSH web（宿主需装 pen-gateway 插件，路径 /api/pen/*）：
 *   GET /api/pen/sessions              会话列表（已折叠）
 *   GET /api/pen/tail?sessionId=&n=    尾部消息 + running（已折叠）
 *   GET /api/pen/prompt?sessionId=&text=   发消息（queue 模式）
 *   GET /api/pen/new?cwd=              新建会话
 *   GET /api/pen/cancel?sessionId=     停止当前轮
 *   GET /api/pen/health                探活
 * 笔端全部走 GET（原生 http 的 POST body 未验证），960x266 横屏。
 *
 * 插件系统：globalThis.__DSHPEN.register({id,name,desc,commands,transform})
 *   commands : [{label,text}] 快捷指令芯片（聊天页）
 *   transform(text) : 显示前文本变换（可做 markdown 精简等）
 * 内置：quick-commands（快捷指令）、text-slim（markdown 精简）
 * ============================================================================
 */
/* [黑屏修复] 原来这里是两行静态 import：
 *   import globalModule from 'global';
 *   import fsMod from 'fs';
 * 设备 /etc/miniapp/resources/framework/js_modules/ 里只有
 * events / qjs-dbus / util，没有 fs；静态 import 在**模块加载期**就失败，
 * 导致 launchApp 拿到 undefined（TypeError: bytecode function expected /
 * not a function）→ 黑屏。改成运行时 require + try/catch 探测后，
 * 即使模块不存在也只是功能降级（缓存走 storage），应用照样能起来。
 * 注意：下面 probeEnv() 本来就是用 require() 动态探测的，作者漏了顶部两行。 */
var FS_CACHE;   /* undefined=未探测, null=不可用, 对象=可用 */

var VER = '1.1.2';
var DEFAULT_SERVER = 'http://192.168.1.119:3080';

function diag(m) { try { console.error('[dshpen] ' + m); } catch (e) {} }
function safeJson(o) {
  try {
    if (o === null || o === undefined) return String(o);
    if (typeof o !== 'object') return String(o);
    var keys = [];
    for (var k in o) { if (keys.length < 12) keys.push(k + ':' + (typeof o[k])); }
    return '{' + keys.join(',') + '}';
  } catch (e) { return '?' }
}

/* ============================================================================
 * 本地缓存（/userdata/dsh）
 * ============================================================================
 * 这个运行时的 JS 只有这些写盘能力：
 *   · fs 模块（readdir/readFile/stat/statfs/mkdir/exists/rm）—— 没有 writeFile！
 *   · $falcon.jsapi.http.downloadFile({url, savePath}) —— savePath 被当作**目录**，
 *     内容落成 <savePath>/<url 的哈希>，之后再 readFile 读回来。
 * 所以「写文件」= 让网关回显同一份内容再 downloadFile 落盘：
 *   /userdata/dsh/cfg/      服务器地址（网关 /api/pen/cfg?text= 回显）
 *   /userdata/dsh/idx/      会话列表快照
 *   /userdata/dsh/s/<会话>/  该会话的完整消息快照（/api/pen/snapshot）
 * 读取一律 dirRead()：取目录里 mtime 最新的那个文件。
 * ========================================================================== */
var CACHE_ROOT = '/userdata/dsh';
var C_CFG = CACHE_ROOT + '/cfg';
var C_IDX = CACHE_ROOT + '/idx';
var C_SES = CACHE_ROOT + '/s';
var C_README = CACHE_ROOT + '/说明.txt';

function fsApi() {
  if (FS_CACHE !== undefined) return FS_CACHE;
  var f = null;
  try {
    var m = require('fs');
    f = (m && m.default) || m;
    if (!f || typeof f.readFile !== 'function') f = null;
  } catch (e) { f = null; }
  if (!f) {
    /* 某些设备把文件能力挂在 $falcon.jsapi.fs 上 */
    try {
      var j = $falcon && $falcon.jsapi;
      if (j && j.fs && typeof j.fs.readFile === 'function') f = j.fs;
    } catch (e) {}
  }
  FS_CACHE = f;
  if (!f) diag('缓存: fs 模块不可用，降级到 storage');
  return f;
}
function httpApi() {
  try { return ($falcon && $falcon.jsapi && $falcon.jsapi.http) || null; } catch (e) { return null; }
}
function ensureDirs(cb) {
  var f = fsApi();
  if (!f) { diag('缓存: fs 不可用，改用 storage'); cb && cb(false); return; }
  var dirs = [CACHE_ROOT, C_CFG, C_IDX, C_SES], left = dirs.length, okAny = false;
  var done = function () { left--; if (left <= 0) { diag('缓存目录就绪 ' + CACHE_ROOT); cb && cb(okAny); } };
  for (var i = 0; i < dirs.length; i++) {
    (function (d) {
      try {
        f.mkdir(d).then(function (r) { if (r) okAny = true; done(); }, function () { done(); });
      } catch (e) { done(); }
    })(dirs[i]);
  }
}
function safeName(id) {
  return String(id || '').replace(/[^A-Za-z0-9_-]/g, '_').slice(0, 80) || 'none';
}
/* 读目录里最新的那个文件（downloadFile 用哈希名，故按 mtime 取新） */
function dirRead(dir, cb) {
  var f = fsApi();
  if (!f) { cb && cb(null); return; }
  var finish = function (t) { cb && cb(t); };
  try {
    f.readdir(dir).then(function (list) {
      var names = [];
      for (var i = 0; i < (list || []).length; i++) {
        var e = list[i];
        var n = (e && e.name) ? e.name : String(e || '');
        if (!n || n.charAt(0) === '.') continue;
        names.push(n);
        if (names.length >= 6) break;
      }
      if (!names.length) { finish(null); return; }
      /* 逐个 stat 取 mtime 最大的 */
      var stats = [], left = names.length, best = 0;
      var pick = function () {
        var idx = 0, mt = -1;
        for (var k = 0; k < stats.length; k++) if (stats[k] > mt) { mt = stats[k]; idx = k; }
        var path = dir + '/' + names[idx];
        try {
          f.readFile(path).then(function (t) { finish(typeof t === 'string' ? t : null); },
                                function () { finish(null); });
        } catch (e) { finish(null); }
      };
      for (var j = 0; j < names.length; j++) {
        (function (nm) {
          try {
            f.stat(dir + '/' + nm).then(function (st) {
              stats.push((st && (st.mtimeMs || st.mtime || 0)) || 0);
              left--; if (left <= 0) pick();
            }, function () { stats.push(0); left--; if (left <= 0) pick(); });
          } catch (e) { stats.push(0); left--; if (left <= 0) pick(); }
        })(names[j]);
      }
    }, function () { finish(null); });
  } catch (e) { finish(null); }
}
/* 读目录里所有文件（按 mtime 新→旧）。loadServer 用它挑第一个“像地址”的文件，
 * 这样即使目录里混进过 404 页面也不会卡住。 */
function dirReadAll(dir, cb) {
  var f = fsApi();
  if (!f) { cb && cb([]); return; }
  try {
    f.readdir(dir).then(function (list) {
      var names = [];
      for (var i = 0; i < (list || []).length; i++) {
        var e = list[i];
        var n = (e && e.name) ? e.name : String(e || '');
        if (!n || n.charAt(0) === '.') continue;
        if (names.length < 10) names.push(n);
      }
      if (!names.length) { cb && cb([]); return; }
      var items = [], left = names.length * 2;
      var maybeDone = function () {
        left--;
        if (left > 0) return;
        items.sort(function (a, b) { return b.mtimeMs - a.mtimeMs; });
        cb && cb(items);
      };
      for (var j = 0; j < names.length; j++) {
        (function (nm) {
          var rec = { name: nm, text: null, mtimeMs: 0 };
          items.push(rec);
          try {
            f.stat(dir + '/' + nm).then(function (st) {
              rec.mtimeMs = (st && (st.mtimeMs || st.mtime || 0)) || 0; maybeDone();
            }, function () { maybeDone(); });
          } catch (e) { maybeDone(); }
          try {
            f.readFile(dir + '/' + nm).then(function (t) {
              rec.text = typeof t === 'string' ? t : null; maybeDone();
            }, function () { maybeDone(); });
          } catch (e) { maybeDone(); }
        })(names[j]);
      }
    }, function () { cb && cb([]); });
  } catch (e) { cb && cb([]); }
}
/* 删掉目录里内容不像地址的垃圾文件（老网关 404 会写进 cfg） */
function dirClean(dir, keepName) {
  var f = fsApi();
  if (!f || typeof f.rm !== 'function') return;
  dirReadAll(dir, function (items) {
    for (var i = 0; i < items.length; i++) {
      var it = items[i];
      if (it.name === keepName) continue;
      var t = String(it.text || '').trim();
      if (/^https?:\/\/[^\s<]+$/.test(t)) continue;   /* 干净的地址文件留 */
      try { f.rm(dir + '/' + it.name); } catch (e) {}
    }
  });
}

/* 让网关回显这段内容，并 downloadFile 落到 dir（= 唯一的写盘通道） */
function dirPut(url, dir, cb) {
  var h = httpApi();
  if (!h || typeof h.downloadFile !== 'function') { cb && cb(false); return; }
  var done = false;
  var fin = function (ok) { if (done) return; done = true; cb && cb(ok); };
  var wd = setTimeout(function () { fin(false); }, 20000);
  try {
    h.downloadFile({ url: url, savePath: dir, timeout: 15 }).then(function (r) {
      clearTimeout(wd);
      var bad = r && typeof r === 'object' && r.error && r.error !== 0;
      if (bad) diag('downloadFile 失败 ' + safeJson(r));
      fin(!bad);
    }, function (e) {
      clearTimeout(wd);
      diag('downloadFile 拒绝 ' + (e && (e.message || e)));
      fin(false);
    });
  } catch (e) {
    clearTimeout(wd);
    diag('downloadFile 抛错 ' + (e && e.message));
    fin(false);
  }
}

/* ---------------- 屏幕 ---------------- */
function detectScreen() {
  var out = { w: 960, h: 266, src: 'default' };
  try {
    var env = ($falcon && $falcon.env) || {};
    var pick = env.screen || env.display || env.windowSize || env.viewport;
    if (pick && pick.width > 100 && pick.height > 60) return { w: pick.width, h: pick.height, src: 'env' };
    var c = env.custom || {};
    var cw = parseInt(c.currentScreenWidth, 10), chh = parseInt(c.currentScreenHeight, 10);
    if (cw > 100 && chh > 60) return { w: cw, h: chh, src: 'env.custom' };
  } catch (e) {}
  return out;
}

/* ---------------- 存储（dino 同款两段式探测） ---------------- */
var STORAGE_MODE = '';
function normStorageStr(v) {
  if (v === null || v === undefined) return null;
  if (typeof v === 'string') return v;
  if (typeof v === 'object' && typeof v.data === 'string') return v.data;
  return String(v);
}
function storageGet(key, cb) {
  var api = $falcon.jsapi.storage;
  try {
    if (STORAGE_MODE === 'pos') {
      api.getStorage(key).then(function (v) { cb(normStorageStr(v)); }, function () { cb(null); });
    } else if (STORAGE_MODE === 'obj') {
      api.getStorage({ key: key }).then(function (v) { cb(normStorageStr(v)); }, function () { cb(null); });
    } else { cb(null); }
  } catch (e) { cb(null); }
}
function storageSet(key, data, cb) {
  var api = $falcon.jsapi.storage;
  try {
    if (STORAGE_MODE === 'pos') {
      api.setStorage(key, data).then(function () { cb && cb(true); }, function () { cb && cb(false); });
    } else if (STORAGE_MODE === 'obj') {
      api.setStorage({ key: key, data: data }).then(function () { cb && cb(true); }, function () { cb && cb(false); });
    } else { cb && cb(false); }
  } catch (e) { cb && cb(false); }
}
function storageProbe() {
  if (STORAGE_MODE) return;
  var api = $falcon.jsapi.storage;
  try {
    api.setStorage('dshpen_probe', '1').then(function () {
      api.getStorage('dshpen_probe').then(function (v) {
        if (v === '1' || (v && v.data === '1')) { STORAGE_MODE = 'pos'; diag('storage: pos'); }
        else tryObject();
      }, function () { tryObject(); });
    }, function () { tryObject(); });
  } catch (e) { tryObject(); }
  function tryObject() {
    try {
      api.setStorage({ key: 'dshpen_probe', data: '1' }).then(function () {
        api.getStorage({ key: 'dshpen_probe' }).then(function (v) {
          if (v === '1' || (v && v.data === '1')) { STORAGE_MODE = 'obj'; diag('storage: obj'); }
          else diag('storage: 均失败');
        }, function () { diag('storage: obj get 失败'); });
      }, function () { diag('storage: obj set 失败'); });
    } catch (e) { diag('storage: obj threw'); }
  }
}

/* ---------------- 系统键盘 IME（dino 同款） ---------------- */
var GM = null, IME_VM = null, IME_HANDLER = false, IME_UUID = null;
function getGM() {
  if (GM) return GM;
  try {
    var m = require('global');
    var G = (m && m.default) || m;
    if (G && G.Global) GM = new G.Global();
    else if (G && typeof G.startTextEdit === 'function') GM = G;
  } catch (e) { GM = null; }
  return GM;
}
function imeRegister(vm) {
  IME_VM = vm;
  if (IME_HANDLER) return;
  var gm = getGM();
  if (!gm || typeof gm.textEditFinished === 'undefined') return;
  IME_HANDLER = imeOnEditFinished;
  gm.textEditFinished.on(IME_HANDLER);
}
function imeOnEditFinished(uuid, jsonData) {
  try {
    if (uuid !== IME_UUID || !IME_VM) return;
    var res = JSON.parse(jsonData);
    var gm = getGM();
    if (gm && typeof gm.closeTextEdit === 'function') gm.closeTextEdit(IME_UUID);
    IME_UUID = null;
    if (!res.editConfirmed) return;
    var text = (res.text || '');
    if (IME_VM.imeMode === 'server') {
      IME_VM.setServer(text);
    } else if (IME_VM.imeMode === 'chat') {
      IME_VM.input = text.replace(/[\n\r]/g, ' ').slice(0, 200);
      IME_VM.send();
    }
  } catch (e) { diag('ime cb err ' + (e && e.message)); }
}
function startIme(current, vm, maxLen, placeholder, mode) {
  var gm = getGM();
  if (!gm || typeof gm.startTextEdit !== 'function') return false;
  imeRegister(vm);
  if (!IME_HANDLER) return false;
  try {
    IME_UUID = gm.startTextEdit(JSON.stringify({
      text: current || '',
      placeholder: placeholder || '输入',
      autofocus: true,
      maxlength: maxLen || 140,
      showCursor: true,
      inputType: 'ZhCNPreferred',
      multiLinesEditVisible: false,
      enterButtonText: '确认'
    }));
    vm.imeMode = mode || 'chat';
    return !!IME_UUID;
  } catch (e) { IME_UUID = null; return false; }
}
function closeIme() {
  if (!IME_UUID) return;
  try {
    var gm = getGM();
    if (gm && typeof gm.closeTextEdit === 'function') gm.closeTextEdit(IME_UUID);
  } catch (e) {}
  IME_UUID = null;
}

/* ---------------- HTTP（GET + 看门狗） ---------------- */
var SERVER = DEFAULT_SERVER;
function bytesToStr(res) {
  if (res === null || res === undefined) return '';
  if (typeof res === 'string') return res;
  try {
    if (typeof TextDecoder !== 'undefined') return new TextDecoder('utf-8').decode(new Uint8Array(res));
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
function penGet(path, cb) {
  var done = false;
  function finish(obj) { if (done) return; done = true; cb(obj); }
  var watchdog = setTimeout(function () { finish(null); }, 15000);
  try {
    $falcon.jsapi.http.request({
      url: SERVER + path,
      method: 'GET',
      headers: ['Accept:application/json'],
      timeout: 12
    }).then(function (res) {
      var payload = res;
      try {
        if (res && typeof res === 'object' && (res.result !== undefined || res.error !== undefined)) payload = res.result;
      } catch (eW) {}
      var obj = null;
      try { obj = JSON.parse(bytesToStr(payload)); } catch (e) {}
      clearTimeout(watchdog);
      finish(obj);
    }, function (err) {
      diag('penGet rejected: ' + err);
      clearTimeout(watchdog);
      finish(null);
    });
  } catch (e) {
    diag('penGet threw ' + (e && e.message));
    clearTimeout(watchdog);
    finish(null);
  }
}

/* ---------------- 插件系统 ---------------- */
var PLUGINS = [];
var PLUG_STATE = {};   /* {id: bool}，缺省 true */
globalThis.__DSHPEN = {
  register: function (p) {
    if (!p || !p.id) return;
    for (var i = 0; i < PLUGINS.length; i++) if (PLUGINS[i].id === p.id) PLUGINS[i] = p;
    if (i >= PLUGINS.length) PLUGINS.push(p);
  },
  plugins: PLUGINS
};
function loadPlugState() {
  storageGet('dshpen_plug_on', function (v) {
    if (!v) return;
    try { PLUG_STATE = JSON.parse(v) || {}; } catch (e) { PLUG_STATE = {}; }
  });
}
function plugEnabled(p) { return PLUG_STATE[p.id] !== false; }
function plugToggle(id) {
  for (var i = 0; i < PLUGINS.length; i++) {
    if (PLUGINS[i].id === id) {
      PLUG_STATE[id] = !plugEnabled(PLUGINS[i]);
      storageSet('dshpen_plug_on', JSON.stringify(PLUG_STATE));
      return plugEnabled(PLUGINS[i]);
    }
  }
  return false;
}
function activeCommands() {
  var out = [];
  for (var i = 0; i < PLUGINS.length; i++) {
    var p = PLUGINS[i];
    if (!plugEnabled(p) || !p.commands) continue;
    for (var j = 0; j < p.commands.length; j++) {
      if (out.length >= 5) return out;
      out.push(p.commands[j]);
    }
  }
  return out;
}
function applyTransforms(text) {
  var t = String(text === undefined || text === null ? '' : text);
  for (var i = 0; i < PLUGINS.length; i++) {
    var p = PLUGINS[i];
    if (plugEnabled(p) && typeof p.transform === 'function') {
      try { t = String(p.transform(t)); } catch (e) {}
    }
  }
  return t;
}

/* 屏幕键盘（dino 同款，输入上限放宽到 URL/命令可用字符集） */
var KB_ROWS = [
  [{ c: '1' }, { c: '2' }, { c: '3' }, { c: '4' }, { c: '5' }, { c: '6' }, { c: '7' }, { c: '8' }, { c: '9' }, { c: '0' }],
  [{ c: 'Q' }, { c: 'W' }, { c: 'E' }, { c: 'R' }, { c: 'T' }, { c: 'Y' }, { c: 'U' }, { c: 'I' }, { c: 'O' }, { c: 'P' }],
  [{ c: 'A' }, { c: 'S' }, { c: 'D' }, { c: 'F' }, { c: 'G' }, { c: 'H' }, { c: 'J' }, { c: 'K' }, { c: 'L' }, { a: 'back', t: '删除' }],
  [{ c: 'Z' }, { c: 'X' }, { c: 'C' }, { c: 'V' }, { c: 'B' }, { c: 'N' }, { c: 'M' }, { a: 'close', t: '收起' }, { a: 'back', t: '删除' }, { a: 'done', t: '发送' }]
];


/* ---------------- 触摸坐标提取（dino 同款多字段兜底） ---------------- */
function touchPos(event) {
  try {
    var lists = [event && event.changedTouches, event && event.touches,
                 event && event.targetTouches];
    var fields = [['clientX', 'clientY'], ['pageX', 'pageY'],
                  ['screenX', 'screenY'], ['x', 'y'],
                  ['posX', 'posY'], ['offsetX', 'offsetY'],
                  ['left', 'top']];
    for (var li = 0; li < lists.length; li++) {
      var list = lists[li];
      if (!list || !list.length) continue;
      for (var ti = 0; ti < Math.min(list.length, 3); ti++) {
        var t = list[ti];
        if (!t || typeof t !== 'object') continue;
        for (var fi = 0; fi < fields.length; fi++) {
          var x = t[fields[fi][0]], y = t[fields[fi][1]];
          if (typeof x === 'number' && isFinite(x) &&
              typeof y === 'number' && isFinite(y)) {
            return { x: x, y: y };
          }
        }
        var nests = [t.position, t.coords, t.point, t.location];
        for (var ni = 0; ni < nests.length; ni++) {
          var n = nests[ni];
          if (!n) continue;
          if (n.length >= 2 && typeof n[0] === 'number' && isFinite(n[0]) &&
              typeof n[1] === 'number' && isFinite(n[1])) {
            return { x: n[0], y: n[1] };
          }
          var nx = n.x !== undefined ? n.x : n.clientX;
          var ny = n.y !== undefined ? n.y : n.clientY;
          if (typeof nx === 'number' && isFinite(nx) &&
              typeof ny === 'number' && isFinite(ny)) {
            return { x: nx, y: ny };
          }
        }
      }
    }
  } catch (e) { diag('touchPos err ' + (e && e.message)); }
  return null;
}

/* ---------------- 主组件 ---------------- */
/* ===== 阅读器式排版常量（照 tools_reader.vue 的做法：自己折行、逐行 <text>）=====
 * 266 - 顶栏 30 - 底栏 38 = 198px 正文区；行盒 32px → 一屏 6 行；每行 37 个全角字。
 * 每行给**显式宽高**，字形永远不被容器裁掉（之前「小字不显示」的根因之一）。 */
var HEAD_H = 34, FOOT_H = 38;
var BODY_H = 266 - HEAD_H - FOOT_H;      /* 194px 正文滚动区 */
var FS = 22;                             /* 气泡内字号 */
var LINE_H = 27;                         /* 气泡内行盒 */
var WRAP_COLS = 26;                      /* 气泡内每行全角字数（约 570px） */
var W_STEP = 20, W_MIN = 100, W_MAX = 560;   /* 气泡文字宽度档位（静态 class，避免动态 style） */
var DshPen = {
  name: 'DshPen',
  props: [],
  data() {
    return {
      ver: VER,
      cw: 960, ch: 266,
      page: 'list',                    /* list | chat | plug | model */
      server: SERVER,
      modelsJson: '[]', curModel: '',
      rev: 0,
      sessionsJson: '[]', listMsg: '连接中…', listErr: false,
      /* 聊天态全部拍平为顶层属性：falcon 只对渲染中直接读取的属性做依赖追踪，
       * 嵌套对象深处的变更不触发重绘（列表页 sessionsJson 是顶层，所以一直正常） */
      chatId: '', chatTitle: '', chatRunning: false, chatSending: false, chatErr: '', ctxPct: 0,
      msgsJson: '[]', topLine: 0, follow: true,
      cacheNote: '',        /* 「已缓存 N 条」之类的小提示 */
      loading: false,       /* 首屏加载中（显示进度条） */
      loadPct: 0,
      olderLoading: false,  /* 加载更早的消息中（顶部按钮里显示进度条） */
      olderPct: 0,
      scKey: 0,             /* 改它 = 重挂 scroller（贴底失效时的兜底） */
      olderMore: false,     /* 是否还有更早的消息可以往上翻 */
      booted: false,
      input: '', imeMode: 'chat', sysKb: false,
    }
  },
  mounted() {
    var self = this;
    var det = detectScreen();
    self.cw = det.w; self.ch = det.h;
    diag('screen ' + det.w + 'x' + det.h + ' (' + det.src + ') v' + VER);
    self.probeEnv();
    storageProbe();   /* 异步探测 storage 用法，下面 loadServer 会重试一次 */
    loadPlugState();
    self.plugJson = JSON.stringify(PLUGINS.map(function (p) {
      return { id: p.id, name: p.name, desc: p.desc || '' };
    }));
    ensureDirs(function () {
      self.loadServer();
    });
  },
  beforeDestroy() { this.stopPoll(); this.stopWatch(); closeIme(); },
  methods: {
    /* ---------- 运行环境探测（一次性，只打日志） ---------- */
    probeEnv() {
      var out = [];
      var mods = ['fs', 'Files', 'files', 'native', 'global'];
      for (var i = 0; i < mods.length; i++) {
        try {
          var m = require(mods[i]);
          if (!m) { out.push(mods[i] + '=null'); continue; }
          var ks = [];
          for (var k in m) { if (ks.length < 24) ks.push(k + ':' + typeof m[k]); }
          out.push(mods[i] + '=[' + ks.join(',') + ']');
        } catch (e) { out.push(mods[i] + ':err(' + (e && e.message) + ')'); }
      }
      try {
        var j = $falcon && $falcon.jsapi ? $falcon.jsapi : null;
        var jk = [];
        for (var k2 in j) { if (jk.length < 24) jk.push(k2); }
        out.push('jsapi=[' + jk.join(',') + ']');
        if (j && j.fs) {
          var fk = [];
          for (var k3 in j.fs) { if (fk.length < 24) fk.push(k3 + ':' + typeof j.fs[k3]); }
          out.push('jsapi.fs=[' + fk.join(',') + ']');
        }
      } catch (e) {}
      try {
        var gm = getGM();
        if (gm) {
          var gk = [];
          for (var k4 in gm) { if (gk.length < 30) gk.push(k4); }
          out.push('global=[' + gk.join(',') + ']');
        } else out.push('global=null');
      } catch (e) {}
      diag('探测 ' + out.join(' | '));
    },
    /* ---------- 服务器地址（/userdata/dsh/cfg 优先，其次 storage） ---------- */
    normServer(t) {
      var x = String(t || '').trim();
      if (!x) return '';
      if (x.indexOf('http') !== 0) x = 'http://' + x;
      x = x.replace(/\/+$/, '');
      return /^https?:\/\/[^\s]+$/.test(x) ? x : '';
    },
    loadServer() {
      var self = this;
      dirReadAll(C_CFG, function (items) {
        var fromFile = '';
        for (var i = 0; i < items.length; i++) {
          var cand = self.normServer(items[i].text);
          if (cand) { fromFile = cand; break; }
        }
        if (fromFile) {
          SERVER = fromFile; self.server = fromFile; self.booted = true;
          diag('服务器地址（缓存文件）: ' + fromFile + '（' + items.length + ' 个候选）');
          dirClean(C_CFG, null);
          self.loadSessions();
          return;
        }
        var tries = 0;
        var readStore = function () {
          storageGet('dshpen_server', function (v) {
            var fromStore = self.normServer(v);
            if (fromStore) {
              SERVER = fromStore; self.server = fromStore; self.booted = true;
              diag('服务器地址（storage）: ' + fromStore);
              self.persistCfg(fromStore);
              self.loadSessions();
              return;
            }
            tries++;
            /* storage 探测是异步的，第一轮可能还没就绪 → 等一会儿再读一次 */
            if (tries < 3) { setTimeout(readStore, 700); return; }
            diag('首次使用：还没有服务器地址 → 进设置页');
            self.booted = true;
            self.page = 'setup';
            self.rev++;
          });
        };
        readStore();
      });
    },
    /* 把地址落到 /userdata/dsh/cfg（走网关 /api/pen/cfg 回显 + downloadFile） */
    persistCfg(text) {
      var self = this;
      var t = self.normServer(text);
      if (!t || self._cfgOk === t || self._cfgNo) return;
      var url = self.cfgUrl(t);
      var t0 = Date.now() - 1000;
      dirPut(url, C_CFG, function (ok) {
        if (!ok) { diag('缓存服务器地址失败（网关可能还没重启）'); return; }
        dirReadAll(C_CFG, function (items) {
          var fresh = null, same = null;
          for (var i = 0; i < items.length; i++) {
            if (self.normServer(items[i].text) !== t) continue;
            if (items[i].mtimeMs >= t0) { fresh = items[i]; break; }
            same = items[i];
          }
          if (fresh || same) {
            self._cfgOk = t;
            diag('服务器地址在笔上 ' + C_CFG + '/' + (fresh ? fresh.name : same.name) +
                 (fresh ? '（本次写入）' : '（已有文件，内容一致）'));
            return;
          }
          {
            self._cfgNo = true;
            diag('网关还没有 /api/pen/h/（重启 dsh web 后才会真写盘）— 先用已有文件/storage');
            dirClean(C_CFG, 'server');
          }
        });
      });
    },
    /* ---------- 会话列表 ---------- */
    loadSessions() {
      var self = this;
      self.listMsg = '连接中…'; self.listErr = false;
      penGet('/api/pen/sessions', function (res) {
        if (!res || !res.ok || !res.sessions) {
          /* 连不上：先把上次缓存的列表摆出来，再看缓存 */
          self.loadCachedSessions(function (okCache) {
            self.listMsg = '连不上 ' + SERVER.replace(/^https?:\/\//, '') +
                (okCache ? '（显示本地缓存；点这里重试）' : '（首次连接请先设好服务器地址；点这里重试）');
            self.listErr = true;
            diag('sessions 失败，缓存=' + okCache);
          });
          return;
        }
        var ss = res.sessions.filter(function (s) { return !s.blank; });
        self.sessionsJson = JSON.stringify(ss);
        self.listMsg = ss.length ? '' : '没有会话，点下方「新对话」';
        self.listErr = false;
        diag('sessions: ' + ss.length);
        /* 顺手把这份列表落盘（下次离线也能看） */
        dirPut(SERVER + '/api/pen/sessions', C_IDX, function (ok) {
          if (!ok) diag('会话列表缓存失败');
        });
        /* 地址回显也顺手补齐（首次连接的场景） */
        self.persistCfg(SERVER);
      });
    },
    tapList() { if (this.listErr) this.loadSessions(); },
    loadCachedSessions(cb) {
      var self = this;
      dirRead(C_IDX, function (txt) {
        var ok = false;
        try {
          var obj = JSON.parse(txt || 'null');
          var ss = (obj && (obj.sessions || obj)) || [];
          if (ss.length) {
            ss = ss.filter(function (x) { return !x.blank; });
            self.sessionsJson = JSON.stringify(ss);
            self.cacheNote = '缓存 ' + ss.length + ' 个会话';
            ok = true;
          }
        } catch (e) { diag('缓存列表解析失败 ' + (e && e.message)); }
        cb && cb(ok);
      });
    },
    clipTitle(t) {
      var x = String(t || '');
      return x.length > 22 ? x.slice(0, 22) + '…' : x;
    },
    hhmm(t) {
      if (!t) return '';
      try {
        var d = new Date(t);
        var h = d.getHours(), m = d.getMinutes();
        return (h < 10 ? '0' : '') + h + ':' + (m < 10 ? '0' : '') + m;
      } catch (e) { return ''; }
    },
    /* ---------- 聊天 ---------- */
    openChat(id, title) {
      var self = this;
      self.stopPoll();
      closeIme(); self.sysKb = false;
      self.chatId = id; self.chatTitle = title || '会话';
      self.msgsJson = '[]'; self.topLine = 0; self.follow = true;
      self.chatRunning = false; self.chatSending = false; self.chatErr = '';
      self.cacheNote = ''; self.olderMore = false;
      self.page = 'chat';
      self._full = null;        /* 完整列表（进会话后才拉） */
      self._watchSeq = 0;
      diag('openChat id=' + String(id).slice(-8) + ' title=' + title);
      self.loadFirstPage();
      penGet('/api/pen/models?sessionId=' + encodeURIComponent(id), function (res) {
        if (res && res.ok) {
          for (var i = 0; i < (res.models || []).length; i++) {
            if (res.models[i].current) self.curModel = res.models[i].label;
          }
          self.rev++;
        }
      });
    },
    /* 首屏：最近 5 条 + 进度条 */
    loadFirstPage() {
      var self = this;
      var id = self.chatId;
      self.loading = true; self.loadPct = 5; self.rev++;
      self._animPct();
      penGet('/api/pen/tail?sessionId=' + encodeURIComponent(id) + '&n=5', function (res) {
        if (self.chatId !== id) return;
        self.loadPct = 100;
        self.loading = false;
        if (res && res.ok) {
          self.applyMessages(res.messages || []);
          self.olderMore = (res.messages || []).length >= 5;
          self.chatRunning = !!res.running;
          self.ctxPct = (res.ctx && typeof res.ctx.pct === 'number') ? res.ctx.pct : 0;
          if (res.title) self.chatTitle = res.title;
          self.follow = true;
          self.rev++;
          self.scrollBottomLater();
          /* 进会话之后才缓存：把完整快照落盘，同时留一份在内存供“往上翻”用 */
          self.cacheFull(id);
          self.startWatch();
        } else {
          self.chatErr = '加载失败：' + ((res && res.error) || '网络');
          self.rev++;
        }
      });
    },
    _animPct() {
      var self = this;
      if (self._pctTimer) clearTimeout(self._pctTimer);
      var step = function () {
        if (!self.loading) return;
        if (self.loadPct < 90) {
          self.loadPct = Math.min(90, self.loadPct + (self.loadPct < 50 ? 9 : 4));
          self.rev++;
        }
        self._pctTimer = setTimeout(step, 90);
      };
      self._pctTimer = setTimeout(step, 90);
    },
    /* 进会话后：把完整对话缓存到 /userdata/dsh/s/<id>（不影响首屏速度） */
    cacheFull(id) {
      var self = this;
      var dir = C_SES + '/' + safeName(id);
      dirPut(self.snapUrl(id), dir, function (ok) {
        if (!ok) { diag('缓存失败（网关无 /api/pen/s/？）'); return; }
        dirRead(dir, function (txt) {
          var snap = null;
          try { snap = JSON.parse(txt || 'null'); } catch (e) {}
          if (!snap || !snap.ok || !snap.messages) { self._noSnapshot = true; return; }
          if (self.chatId !== id) return;
          self._full = snap.messages;
          self.olderMore = self._full.length > self.shownCount();
          self.cacheNote = '已存笔上 ' + self._full.length + ' 条';
          self.rev++;
          diag('缓存完成 ' + self._full.length + ' 条');
        });
      });
    },
    _animOlderPct() {
      var self = this;
      if (self._opctTimer) clearTimeout(self._opctTimer);
      var step = function () {
        if (!self.olderLoading) return;
        if (self.olderPct < 90) {
          self.olderPct = Math.min(90, self.olderPct + (self.olderPct < 50 ? 10 : 4));
          self.rev++;
        }
        self._opctTimer = setTimeout(step, 80);
      };
      self._opctTimer = setTimeout(step, 80);
    },
    shownCount() {
      try { return JSON.parse(this.msgsJson || '[]').length; } catch (e) { return 0; }
    },
    applyMessages(list) {
      var msgs = (list || []).map(function (m) {
        return { role: m.role, text: applyTransforms(m.text), seq: m.seq };
      });
      this.msgsJson = JSON.stringify(msgs);
      var last = msgs[msgs.length - 1];
      if (last && typeof last.seq === 'number') this._watchSeq = last.seq;
    },
    /* 往上翻到头：再加载 5 条更早的（不显示进度条） */
    loadOlder() {
      var self = this;
      if (self.loading || self._loadingOlder) return;
      var cur = self.msgs();
      var oldestSeq = null;
      for (var i = 0; i < cur.length; i++) {
        if (typeof cur[i].seq === 'number') { oldestSeq = cur[i].seq; break; }
      }
      self._loadingOlder = true;
      self.olderLoading = true;
      self.olderPct = 5;
      self.rev++;
      self._animOlderPct();
      var prepend = function (older) {
        self._loadingOlder = false;
        self.olderLoading = false;
        self.olderPct = 100;
        if (!older || !older.length) { self.olderMore = false; self.rev++; return; }
        var merged = older.concat(cur);
        self.msgsJson = JSON.stringify(merged);
        self.olderMore = older.length >= 5;
        self.rev++;
        diag('往上翻：+' + older.length + ' 条，共 ' + merged.length);
        /* 把视口锚回刚才那一条，避免内容跳动 */
        var anchorBack = function () {
          try {
            var ref = self.$refs && self.$refs.anchor;
            var dom = self.$page && self.$page.$dom;
            if (ref && dom && typeof dom.scrollToElement === 'function') {
              dom.scrollToElement(ref, { offset: 0, animated: false });
            }
          } catch (e) {}
        };
        if (typeof self.$nextTick === 'function') self.$nextTick(anchorBack);
        else setTimeout(anchorBack, 0);
      };
      /* 先看内存里的完整快照 */
      if (self._full && oldestSeq !== null) {
        var idx = -1;
        for (var k = self._full.length - 1; k >= 0; k--) {
          if (self._full[k].seq === oldestSeq) { idx = k; break; }
        }
        if (idx < 0) {
          for (var k2 = 0; k2 < self._full.length; k2++) {
            if (self._full[k2].seq === oldestSeq) { idx = k2; break; }
          }
        }
        if (idx > 0) {
          var older = self._full.slice(Math.max(0, idx - 5), idx).map(function (m) {
            return { role: m.role, text: applyTransforms(m.text), seq: m.seq };
          });
          prepend(older);
          return;
        }
      }
      if (oldestSeq === null) { self._loadingOlder = false; self.olderMore = false; return; }
      var want = cur.length + 5;
      /* 兜底路径：直接向服务器要「已显示 + 5」条尾部消息，多出来的就是更早的 5 条。
       * 这样老网关（没有 /before）也能往上翻。 */
      var viaTail = function () {
        penGet('/api/pen/tail?sessionId=' + encodeURIComponent(self.chatId) + '&n=' + want, function (res) {
          if (!res || !res.ok || !res.messages) {
            self._loadingOlder = false; self.olderLoading = false;
            self.olderMore = false;
            diag('往上翻失败（tail 兜底也不可用）');
            self.rev++;
            return;
          }
          var list = res.messages.map(function (m) {
            return { role: m.role, text: applyTransforms(m.text), seq: m.seq };
          });
          if (list.length <= cur.length) {
            self._loadingOlder = false; self.olderLoading = false;
            self.olderMore = false;
            self.rev++;
            return;
          }
          var extra = list.slice(0, list.length - cur.length);
          prepend(extra);
        });
      };
      if (self._noBefore) { viaTail(); return; }
      penGet('/api/pen/before?sessionId=' + encodeURIComponent(self.chatId) +
             '&seq=' + oldestSeq + '&n=5', function (res) {
        if (!res || !res.ok) {
          self._noBefore = true;
          self._loadingOlder = false; self.olderLoading = false;
          diag('/api/pen/before 不可用 → 改用 tail 兜底翻页');
          viaTail();
          return;
        }
        var older = (res.messages || []).map(function (m) {
          return { role: m.role, text: applyTransforms(m.text), seq: m.seq };
        });
        prepend(older);
      });
    },
    /* 长轮询：服务器端等你这个会话有新动静就回（近似推送） */
    startWatch() {
      var self = this;
      self.stopWatch();
      var tick = function () {
        if (self.page !== 'chat' || !self.chatId) return;
        var id = self.chatId;
        var watchUrl = self._noWatch
          ? ('/api/pen/tail?sessionId=' + encodeURIComponent(id) + '&n=5')
          : ('/api/pen/watch?sessionId=' + encodeURIComponent(id) +
             '&since=' + (self._watchSeq || 0) + '&timeout=12');
        penGet(watchUrl, function (res) {
          if (self.chatId !== id) return;
          if (res && res.ok) {
            if (typeof res.updatedAt === 'number') self._watchSeq = Math.max(self._watchSeq || 0, res.updatedAt);
            if ((self._noWatch || res.changed) && res.messages) {
              var cur = self.msgs();
              var tailMsgs = (res.messages || []).map(function (m) {
                return { role: m.role, text: applyTransforms(m.text), seq: m.seq };
              });
              /* 只保留最近 5 条 + 已加载的更早部分 */
              var keep = Math.max(0, cur.length - 5);
              self.msgsJson = JSON.stringify(cur.slice(0, keep).concat(tailMsgs.slice(-5)));
              self.chatRunning = !!res.running;
              self.ctxPct = (res.ctx && typeof res.ctx.pct === 'number') ? res.ctx.pct : 0;
              if (self.follow) self.scrollBottomLater();
              self.rev++;
            } else {
              self.chatRunning = !!res.running;
              self.ctxPct = (res.ctx && typeof res.ctx.pct === 'number') ? res.ctx.pct : 0;
              self.rev++;
            }
          }
          /* 失败退避：网关还没有 /watch 时别打成一串请求 */
          if (!res || !res.ok) {
            self._watchFail = (self._watchFail || 0) + 1;
            if (self._watchFail === 3 && !self._noWatch) {
              self._noWatch = true;
              diag('/api/pen/watch 不可用 → 改用 3s 轮询 /tail');
            }
          } else {
            self._watchFail = 0;
          }
          var delay = (res && res.ok) ? 300 : (self._noWatch ? 2500 : 1500);
          self._watchTimer = setTimeout(tick, delay);
        });
      };
      self._watchTimer = setTimeout(tick, 300);
    },
    stopWatch() {
      if (this._watchTimer) { clearTimeout(this._watchTimer); this._watchTimer = 0; }
      if (this._pctTimer) { clearTimeout(this._pctTimer); this._pctTimer = 0; }
    },
    /* 把一份快照（/snapshot 或 /tail 的返回）灌进 UI */
    applySnapshot(res) {
      var self = this;
      var msgs = (res.messages || []).map(function (m) {
        return { role: m.role, text: applyTransforms(m.text) };
      });
      /* 完整对话：不再做条数/字数截断 */
      self.msgsJson = JSON.stringify(msgs);
      self.chatRunning = !!res.running;
      self.chatSending = false;
      self.chatErr = '';
      self.ctxPct = (res.ctx && typeof res.ctx.pct === 'number') ? res.ctx.pct : 0;
      if (res.title) self.chatTitle = res.title;
      self.cacheNote = msgs.length ? ('已存笔上 ' + msgs.length + ' 条') : '';
      self.rev++;
      diag('快照 msgs=' + msgs.length + ' run=' + self.chatRunning + ' follow=' + self.follow);
      if (self.follow) self.scrollBottomLater();
    },
    /* 缓存用的取数 URL：必须是**无 query** 的路径式接口
     * （downloadFile 会把 ?a=b 丢掉，实测网关收到的是空参数） */
    snapUrl(id) {
      return SERVER + '/api/pen/s/' + encodeURIComponent(id);
    },
    /* 配置回显 URL：把文本 hex 编码塞进路径 */
    cfgUrl(text) {
      var hex = '';
      for (var i = 0; i < text.length; i++) {
        var c = text.charCodeAt(i) & 0xff;
        hex += (c < 16 ? '0' : '') + c.toString(16);
      }
      return SERVER + '/api/pen/h/' + hex;
    },
    /* 拉一次：downloadFile 落盘到缓存目录 → readFile 读回 → 渲染。
     * 这样「屏幕上看到的」和「存到 /userdata/dsh 的」是同一份数据。 */
    pollOnce(cb) {
      var self = this;
      if (!self.chatId) { cb && cb(); return; }
      var id = self.chatId;
      var dir = C_SES + '/' + safeName(id);
      var finished = false;
      var fin = function () { if (finished) return; finished = true; cb && cb(); };

      /* 连 downloadFile 都不行时，至少用内存请求把界面刷出来 */
      var memFallback = function (why) {
        if (why) diag('pollOnce 退回内存请求: ' + why);
        penGet('/api/pen/tail?sessionId=' + encodeURIComponent(id) + '&n=200', function (res) {
          if (res && res.ok) {
            if (self.chatId === id) self.applySnapshot(res);
          } else {
            self.chatErr = '刷新失败，稍后重试';
            diag('tail 也失败: ' + safeJson(res));
            self.rev++;
          }
          fin();
        });
      };

      var attempt = function (retry) {
        dirPut(self.snapUrl(id), dir, function (okPut) {
          if (!okPut) { memFallback('snapshot 下载失败'); return; }
          dirRead(dir, function (txt) {
            var snap = null;
            try { snap = JSON.parse(txt || 'null'); } catch (e) {}
            if (snap && snap.ok && snap.messages) {
              if (self.chatId === id) self.applySnapshot(snap);
              fin();
              return;
            }
            if (retry && !self._noSnapshot) {
              /* 网关还没有 /api/pen/s/（没重启）→ 内存请求兜底并停止落盘 */
              self._noSnapshot = true;
              attempt(false);
              return;
            }
            memFallback('缓存内容不可用');
          });
        });
      };

      try {
        if (self._noSnapshot) { memFallback('已知无 /api/pen/s/'); return; }
        attempt(true);
      } catch (e) {
        diag('pollOnce 抛错 ' + (e && e.message));
        memFallback('异常');
      }
    },
    pollLoop() {
      var self = this;
      self.stopPoll();
      var tick = function () {
        if (self.page !== 'chat' || !self.chatId) return;
        self.pollOnce(function () {
          self._pollTimer = setTimeout(tick, 2500);
        });
      };
      self._pollTimer = setTimeout(tick, 2500);
    },
    stopPoll() {
      if (this._pollTimer) {
        clearTimeout(this._pollTimer);
        this._pollTimer = 0;
      }
    },
    msgs() { try { return JSON.parse(this.msgsJson || '[]'); } catch (e) { return []; } },
    /* ============ 网页式聊天排版（DSH 网页风：左右气泡 + 原生 scroller 滚动）============
     * 折行我们自己算（falcon 的文字折行不可控），每行一个 <text>；
     * 宽度按 20px 档位量化成静态 class（改宽度不碰动态 style，避开 falcon 的坑）；
     * 滚动交给 <scroller>（原生手势 + 惯性，丝滑且不触发重渲染）。 */
    chW(ch) { return ch.charCodeAt(0) > 0xff ? 1 : 0.55; },
    wrapText(text, cols) {
      var s = String(text === undefined || text === null ? '' : text);
      var out = [], line = '', w = 0;
      for (var i = 0; i < s.length; i++) {
        var ch = s.charAt(i);
        if (ch === '\r') continue;
        if (ch === '\n') { out.push(line); line = ''; w = 0; continue; }
        var cw = this.chW(ch);
        if (w + cw > cols) { out.push(line); line = ''; w = 0; }
        line += ch; w += cw;
      }
      out.push(line);
      return out;
    },
    /* 一行文字的像素宽度（估算后向上取到档位） */
    linePx(t) {
      var w = 0;
      for (var i = 0; i < t.length; i++) {
        w += this.chW(t.charAt(i)) * FS;
      }
      var q = Math.ceil((w + 6) / W_STEP) * W_STEP;
      if (q < W_MIN) q = W_MIN;
      if (q > W_MAX) q = W_MAX;
      return q;
    },
    msgs() { try { return JSON.parse(this.msgsJson || '[]'); } catch (e) { return []; } },
    sessionRows() {
      var out = [];
      try {
        var ss = JSON.parse(this.sessionsJson || '[]');
        for (var i = 0; i < ss.length; i++) {
          out.push({
            id: ss[i].id,
            title: String(ss[i].title || '（无标题）'),
            running: !!ss[i].running,
            time: this.hhmm(ss[i].updatedAt)
          });
        }
      } catch (e) {}
      return out;
    },
    /* ---- 聊天：消息 → 气泡块 ---- */
    chatBlocks() {
      var self = this;
      var out = [];
      var msgs = self.msgs();
      /* 安全护栏：超长会话只画最近 40 条（200 条 ≈ 1400 个 text 节点会把运行时拖死） */
      if (msgs.length > 40) msgs = msgs.slice(msgs.length - 40);
      var totalAll = msgs.length;
      if (!totalAll) {
        out.push({ kind: 'sys', text: self.chatSending ? '发送中…' : '还没有消息，点底部输入框说第一句' });
        if (self.chatErr) out.push({ kind: 'sys', text: self.chatErr, err: true });
        return out;
      }
      /* 顶部：加载更早的按钮（加载中显示进度条）；到顶不再自动加载 */
      if (self.olderMore || self.olderLoading) {
        out.push({
          kind: 'more',
          text: self.olderLoading ? '正在加载更早的对话…' : '↑ 加载更早的对话',
          tap: function () { if (!self.olderLoading) self.loadOlder(); }
        });
        if (self.olderLoading) out.push({ kind: 'bar', pct: self.olderPct });
      }
      for (var i = 0; i < msgs.length; i++) {
        var m = msgs[i] || {};
        var me = m.role === 'user';
        var parts = self.wrapText(m.text, WRAP_COLS);
        /* 单条最多画 80 行（≈2000 字），再多就折起来——防止一条巨型回复拖垮渲染 */
        if (parts.length > 80) {
          parts = parts.slice(0, 80);
          parts[79] = parts[79] + ' …';
        }
        var maxW = W_MIN, j;
        for (j = 0; j < parts.length; j++) {
          var px = self.linePx(parts[j]);
          if (px > maxW) maxW = px;
        }
        out.push({ kind: 'bubble', me: me, lines: parts, w: maxW });
      }
      if (self.chatRunning) out.push({ kind: 'sys', text: 'DSH 正在回复…' });
      if (self.chatSending) out.push({ kind: 'sys', text: '发送中…' });
      if (self.chatErr) out.push({ kind: 'sys', text: self.chatErr, err: true });
      if (!out.length) out.push({ kind: 'sys', text: '还没有消息，点底部输入框说第一句' });
      return out;
    },
    listBlocks() {
      var self = this;
      var out = [];
      if (self.listMsg) out.push({ kind: 'sys', text: self.listMsg, err: self.listErr });
      var rows = self.sessionRows();
      for (var i = 0; i < rows.length; i++) {
        (function (row) {
          out.push({
            kind: 'row', title: row.title, time: row.time, running: row.running,
            tap: function () { self.openChat(row.id, row.title); }
          });
        })(rows[i]);
      }
      if (!rows.length && !self.listMsg) out.push({ kind: 'sys', text: '没有会话，点底部「+ 新对话」' });
      return out;
    },
    modelBlocks() {
      var self = this;
      var out = [];
      var rows = self.modelRows();
      for (var i = 0; i < rows.length; i++) {
        (function (row) {
          out.push({
            kind: 'row', title: String(row.label || row.model), time: row.group || '',
            running: !!row.current,
            tap: function () { self.tapModel(row); }
          });
        })(rows[i]);
      }
      if (!rows.length) out.push({ kind: 'sys', text: '没有可用模型' });
      return out;
    },
    plugBlocks() {
      var self = this;
      var out = [];
      var rows = self.plugRows();
      for (var i = 0; i < rows.length; i++) {
        (function (row) {
          var on = self.plugStateOf(row.id);
          out.push({
            kind: 'row', title: row.name, time: on ? '已启用' : '已停用',
            desc: row.desc || '', running: on,
            tap: function () { self.togglePlug(row.id); }
          });
        })(rows[i]);
      }
      return out;
    },
    view() {
      var self = this;
      var v = { blocks: [], title: '', sub: '', inp: '', footR: '', placeholder: '' };
      if (self.page === 'setup') {
        v.title = '设置 DSH 服务器';
        v.sub = '首次使用';
        v.blocks = [
          { kind: 'sys', text: '点底部输入框，填 PC 上 dsh web 的地址' },
          { kind: 'sys', text: '例如：192.168.1.119:3080' },
          { kind: 'sys', text: '对话会自动缓存到笔上：/userdata/dsh' },
          { kind: 'sys', text: '设好地址后回到这里点「重试」即可' }
        ];
        v.inp = self.server ? self.server : ('点这里输入服务器地址（默认 ' + DEFAULT_SERVER.replace(/^https?:\/\//, '') + '）');
        v.inpHas = !!self.server;
        v.footR = '用默认';
        return v;
      }
      if (self.page === 'chat') {
        v.title = self.chatTitle || '会话';
        v.sub = (self.chatRunning ? '生成中 · ' : '') + (self.curModel || '默认模型') +
                (self.ctxPct > 0 ? ' · ' + self.ctxPct + '%' : '') +
                (self.cacheNote ? ' · ' + self.cacheNote : '');
        v.blocks = self.chatBlocks();
        if (self.loading) v.blocks.unshift({ kind: 'bar', pct: self.loadPct });
        v.inp = self.input || '点这里输入，回车发送';
        v.inpHas = !!self.input;
        v.footR = '';   /* 底栏不再放「回到底部」，只用上面的悬浮徽章 */
      } else if (self.page === 'model') {
        v.title = '选择模型';
        v.sub = '点一行即切换';
        v.blocks = self.modelBlocks();
        v.inp = '返回对话';
        v.footR = '';
      } else if (self.page === 'plug') {
        v.title = '插件';
        v.sub = self.plugRows().length + ' 个';
        v.blocks = self.plugBlocks();
        v.inp = '返回对话';
        v.footR = '';
      } else {
        v.title = '笔上DSH v' + self.ver;
        v.sub = String(self.server || '').replace(/^https?:\/\//, '') + (self.cacheNote ? ' · ' + self.cacheNote : '');
        v.blocks = self.listBlocks();
        v.inp = '+ 新对话';
        v.footR = '插件';
      }
      /* 自检：这一屏到底有哪些块（远程排障用；内容不变不重复打） */
      var parts = [];
      for (var i = 0; i < v.blocks.length && i < 12; i++) {
        var b = v.blocks[i];
        if (b.kind === 'bubble') parts.push((b.me ? '我' : 'AI') + '(' + b.lines.length + '行/' + b.w + 'px)' + String(b.lines[0] || '').slice(0, 10));
        else if (b.kind === 'row') parts.push('行:' + String(b.title || '').slice(0, 12) + (b.running ? '[on]' : ''));
        else parts.push('注:' + String(b.text || '').slice(0, 20));
      }
      var sig = self.page + '|' + v.title + '|' + parts.join(';');
      if (sig !== self._lastSig) {
        self._lastSig = sig;
        diag('视图[' + self.page + '] ' + v.title + ' / ' + v.sub + ' / ' + v.blocks.length + '块: ' + parts.join(' ‖ '));
      }
      return v;
    },
    /* ---- 交互：全部用 click（div 包住，避免 text 不触发）---- */
    tapHeadLeft() {
      if (this.page === 'setup') return;
      if (this.page === 'chat') { this.backList(); return; }
      if (this.page === 'list') { this.openPlug(); return; }
      this.page = 'chat'; this.follow = true; this.rev++; this.scrollBottomLater();
    },
    tapHeadRight() {
      if (this.page === 'setup') { this.editServer(); return; }
      if (this.page === 'chat') { this.openModel(); return; }
      if (this.page === 'list') { this.editServer(); return; }
    },
    tapFootLeft() {
      if (this.page === 'setup') { this.editServer(); return; }
      if (this.page === 'chat') { this.tapInput(); return; }
      if (this.page === 'list') { this.newChat(); return; }
      this.page = 'chat'; this.follow = true; this.rev++; this.scrollBottomLater();
    },
    tapFootRight() {
      diag('点到底栏右侧 page=' + this.page + ' follow=' + this.follow);
      if (this.page === 'setup') { this.setServer(DEFAULT_SERVER); return; }
      if (this.page === 'list') { this.openPlug(); return; }
      if (this.page === 'plug' || this.page === 'model') {
        this.page = 'chat'; this.follow = true; this.rev++; this.scrollBottomSoon(); return;
      }
      this.follow = true;
      this._ignoreScrollUntil = Date.now() + 700;
      this.rev++;
      var before = this._scrollY;
      diag('点到底栏右侧 page=' + this.page + ' y=' + before);
      this.scrollBottomSoon();
      /* 兜底：位置没变（或压根没有 scroll 事件）→ 重挂 scroller 裁到最近 5 条 = 视觉上就是底部 */
      var self = this;
      setTimeout(function () {
        if (!self.follow) return;
        var moved = (typeof before === 'number' && typeof self._scrollY === 'number' &&
                     self._scrollY !== before);
        diag('贴底校验 y=' + self._scrollY + ' 之前=' + before + ' moved=' + moved);
        if (moved) return;
        self.resetToLatest();
      }, 500);
    },
    /* 贴底 API 不生效时的兜底：只保留最近 5 条 + 重挂 scroller（滚动量归零 = 底部） */
    resetToLatest() {
      var self = this;
      var msgs = self.msgs();
      if (msgs.length > 5) self.msgsJson = JSON.stringify(msgs.slice(msgs.length - 5));
      self.olderMore = true;
      self.scKey = (self.scKey || 0) + 1;
      self.follow = true;
      self._ignoreScrollUntil = Date.now() + 800;
      self._scrollY = 0;
      self.rev++;
      diag('贴底兜底 → 重挂 scroller（显示最近 5 条）');
    },
    /* ---- 滚动：<scroller> + $page.$dom.scrollToElement 贴底 ---- */
    scrollBottom(animated) {
      var self = this;
      var ref = null, sc = null, dom = null;
      try { ref = self.$refs && self.$refs.bottom; } catch (e) {}
      try { sc = self.$refs && self.$refs.sc; } catch (e) {}
      try { dom = self.$page && self.$page.$dom; } catch (e) {}
      if (dom && typeof dom.scrollToElement === 'function' && ref) {
        try {
          dom.scrollToElement(ref, { offset: 0, animated: !!animated });
          if (self._scrollApi !== 'dom') { self._scrollApi = 'dom'; diag('贴底 → $page.$dom.scrollToElement'); }
          return true;
        } catch (e) { diag('scrollToElement 抛错 ' + (e && e.message)); }
      }
      if (dom && typeof dom.scrollToElement === 'function' && ref) {
        /* 有些实现按「元素顶对齐视口顶」算，末端元素会被夹到底部；这里再补一次 */
        try { dom.scrollToElement(ref, { offset: 100000, animated: false }); } catch (e) {}
      }
      if (sc && typeof sc.scrollTo === 'function') {
        try {
          sc.scrollTo(0, 99999);
          if (self._scrollApi !== 'sc') { self._scrollApi = 'sc'; diag('贴底 → scroller.scrollTo'); }
          return true;
        } catch (e) {}
      }
      if (!self._scrollNa) { self._scrollNa = true; diag('没有可用的贴底 API（ref=' + !!ref + ' dom=' + !!dom + '）'); }
      return false;
    },
    scrollBottomSoon() {
      var self = this;
      var ds = [0, 120, 400, 900];
      for (var i = 0; i < ds.length; i++) {
        (function (d) { setTimeout(function () { if (self.follow) self.scrollBottom(false); }, d); })(ds[i]);
      }
    },
    scrollBottomLater() {
      var self = this;
      try {
        self.$nextTick(function () { self.scrollBottom(false); });
      } catch (e) { self.scrollBottom(false); }
    },
    evNum(o, k) {
      try {
        if (!o) return null;
        var v = o[k];
        if (typeof v === 'number' && isFinite(v)) return v;
        if (typeof v === 'string' && v !== '' && isFinite(Number(v))) return Number(v);
      } catch (e) {}
      return null;
    },
    evObj(e, key) {
      var cands = [e && e[key], e && e.detail && e.detail[key], e && e.nativeEvent && e.nativeEvent[key],
                   e && e.target && e.target[key], e && e.value && e.value[key]];
      for (var i = 0; i < cands.length; i++) if (cands[i] && typeof cands[i] === 'object') return cands[i];
      return null;
    },
    onScroll(e) {
      var off = this.evObj(e, 'contentOffset');
      var size = this.evObj(e, 'contentSize');
      var y = this.evNum(off, 'y');
      if (y === null && off) y = this.evNum(off, 'top');
      var vh = this.evNum(off, 'height');
      var chH = this.evNum(size, 'height');
      if (y === null) {
        if (this._scrollDbg !== 'yshape') {
          this._scrollDbg = 'yshape';
          diag('scroll 事件形状未知: ' + safeJson(e));
        }
        return;
      }
      this._scrollY = y; this._scrollContentH = chH; this._scrollVH = vh;
      if (chH === null) return;
      if (this._ignoreScrollUntil && Date.now() < this._ignoreScrollUntil) return;   /* 刚点了「回到底部」 */
      var atBottom = (chH - (y + (vh || BODY_H))) < 30;
      if (atBottom !== this.follow) {
        this.follow = atBottom;
        this.rev++;
        diag('scroll y=' + Math.round(y) + ' h=' + Math.round(chH) + ' follow=' + atBottom);
      }
      /* 到顶不再自动加载：顶部的「加载更早的对话」按钮负责 */
    },
    backList() {
      var self = this;
      self.stopPoll(); self.stopWatch();
      closeIme(); self.sysKb = false;
      self.page = 'list';
      self.topLine = 0; self.follow = true;
      self.loadSessions();
    },
    send() {
      var self = this;
      var text = (self.input || '').trim();
      if (!text || !self.chatId || self.chatSending) return;
      self.chatSending = true; self.chatErr = '';
      self.input = ''; self.sysKb = false; closeIme();
      /* 乐观插入用户消息，真实状态靠轮询收敛 */
      var ms = self.msgs();
      ms.push({ role: 'user', text: text });
      self.msgsJson = JSON.stringify(ms);
      self.follow = true;
      self.scrollBottomLater();
      penGet('/api/pen/prompt?sessionId=' + encodeURIComponent(self.chatId) +
             '&text=' + encodeURIComponent(text), function (res) {
        if (!res || !res.ok) {
          self.chatErr = '发送失败：' + ((res && res.error) || '网络');
        }
        self.chatSending = false;
      });
    },
    quickSend(item) { this.input = item.text || ''; this.send(); },
    cancelRun() {
      var self = this;
      if (!self.chatId) return;
      penGet('/api/pen/cancel?sessionId=' + encodeURIComponent(self.chatId), function (res) {
        diag('cancel: ' + JSON.stringify(res));
        self.pollOnce();
      });
    },
    newChat() {
      var self = this;
      self.listMsg = '创建中…';
      penGet('/api/pen/new', function (res) {
        if (res && res.ok && res.sessionId) {
          self.openChat(res.sessionId, '新对话');
        } else {
          self.listMsg = '创建失败：' + ((res && res.error) || '网络');
          self.listErr = true;
        }
      });
    },
    /* ---------- 输入 ---------- */
    tapInput() {
      var self = this;
      var okIme = startIme(self.input, self, 200, '给 AI 输入（可中文）', 'chat');
      self.sysKb = !okIme;
      diag('tapInput ime=' + okIme);
    },
    kbPress(k) {
      try {
        if (k.a === 'done') { this.send(); return; }
        if (k.a === 'back') { this.input = this.input.slice(0, -1); return; }
        if (k.a === 'close') { this.sysKb = false; return; }
        if (this.input.length >= 140) return;
        this.input += k.c;
      } catch (e) { diag('kbPress err ' + (e && e.message)); }
    },
    /* ---------- 服务器 ---------- */
    setServer(text) {
      var self = this;
      var t = self.normServer(text);
      if (!t) { self.chatErr = '地址不合法（例：192.168.1.119:3080）'; return; }
      SERVER = t; self.server = t;
      storageSet('dshpen_server', t);
      self.persistCfg(t);
      self.cacheNote = '';
      self.page = 'list';
      self.listMsg = '连接中…';
      self.listErr = false;
      self.rev++;
      diag('setServer → ' + t);
      self.loadSessions();
    },
    editServer() {
      var self = this;
      var okIme = startIme(self.server, self, 120, 'http://192.168.x.x:3080', 'server');
      if (!okIme) diag('editServer: 系统键盘不可用');
    },
    kbTapServer() {
      /* 屏幕键盘回退时改服务器：跳到聊天页输入框逻辑不适用，直接提示用 IME */
      diag('server edit via kb 不支持，请用系统键盘');
    },
    /* ---------- 模型选择 ---------- */
    openModel() {
      var self = this;
      if (!self.chatId) return;
      penGet('/api/pen/models?sessionId=' + encodeURIComponent(self.chatId), function (res) {
        if (!res || !res.ok) { self.chatErr = '取模型失败：' + ((res && res.error) || '网络'); return; }
        self.modelsJson = JSON.stringify(res.models || []);
        for (var i = 0; i < (res.models || []).length; i++) {
          if (res.models[i].current) self.curModel = res.models[i].label;
        }
        self.page = 'model'; self.topLine = 0; self.follow = true; self.rev++;
      });
    },
    modelRows() { try { return JSON.parse(this.modelsJson || '[]'); } catch (e) { return []; } },
    tapModel(row) {
      var self = this;
      self.curModel = row.label;
      penGet('/api/pen/setmodel?sessionId=' + encodeURIComponent(self.chatId) +
             '&provider=' + encodeURIComponent(row.provider) +
             '&model=' + encodeURIComponent(row.model), function (res) {
        if (!res || !res.ok) {
          self.chatErr = '切换失败：' + ((res && res.error) || '网络');
          return;
        }
        self.page = 'chat'; self.follow = true; self.rev++;
        self.pollOnce();
      });
    },
    /* ---------- 插件页 ---------- */
    openPlug() { this.page = 'plug'; this.topLine = 0; this.follow = true; this.rev++; },
    plugRows() { try { return JSON.parse(this.plugJson || '[]'); } catch (e) { return []; } },
    plugStateOf(id) { return plugEnabled({ id: id }); },
    togglePlug(id) { plugToggle(id); this.rev++; }
  }
};

/* ---------------- 渲染：DSH 网页风（左右气泡 + 原生 scroller 滚动） ----------------
 * 结构：顶栏(标题/模型·上下文) + <scroller>(气泡流) + 底栏(输入框/动作)。
 * 折行与宽度我们自己算，每行一个 <text>（宽高写死，字形不会被裁）；
 * 滚动交给 <scroller> 原生手势，JavaScript 不参与，所以是丝滑的。 */
DshPen.render = function () {
  var _vm = this; var _h = _vm.$createElement; var _c = _vm._self._c || _h;
  try {
  var v = _vm.view();
  var blocks = [];
  var i, j;
  var anchorIdx = -1;
  for (i = 0; i < v.blocks.length; i++) {
    if (v.blocks[i].kind === 'bubble') { anchorIdx = i; break; }
  }
  for (i = 0; i < v.blocks.length; i++) {
    var b = v.blocks[i];
    var key = 'b' + i;
    if (b.kind === 'more') {
      blocks.push(_c('div', { key: key, staticClass: ["more"], on: { "click": b.tap } }, [
        _c('text', { staticClass: ["more-t"] }, [_vm._v(_vm._s(b.text))])
      ]));
      continue;
    }
    if (b.kind === 'bar') {
      var pctCls = 'pb' + (Math.max(0, Math.min(100, Math.round(b.pct / 4) * 4)));
      blocks.push(_c('div', { key: key, staticClass: ["barwrap"] }, [
        _c('div', { staticClass: ["bar", pctCls] }, [_vm._v(" ")])
      ]));
      continue;
    }
    if (b.kind === 'bubble') {
      var lines = [];
      for (j = 0; j < b.lines.length; j++) {
        lines.push(_c('text', {
          key: key + 't' + j,
          staticClass: [(b.me ? 'tu' : 'ta') + b.w]
        }, [_vm._v(_vm._s(b.lines[j] === '' ? ' ' : b.lines[j]))]));
      }
      blocks.push(_c('div', {
        key: key,
        ref: i === anchorIdx ? 'anchor' : undefined,
        staticClass: b.me ? ["mr", "mr-me"] : ["mr"]
      }, [
        _c('div', { staticClass: [(b.me ? 'bu' : 'ba') + (b.w + 20)] }, lines)
      ]));
    } else if (b.kind === 'row') {
      blocks.push(_c('div', { key: key, staticClass: ["rw"], on: { "click": b.tap } }, [
        _c('text', { staticClass: b.running ? ["rw-t", "rw-t-on"] : ["rw-t"] }, [_vm._v(_vm._s(b.title))]),
        _c('text', { staticClass: ["rw-r"] }, [_vm._v(_vm._s(b.time))])
      ]));
    } else {
      blocks.push(_c('div', { key: key, staticClass: ["sy"] }, [
        _c('text', { staticClass: b.err ? ["sy-t", "sy-err"] : ["sy-t"] }, [_vm._v(_vm._s(b.text))])
      ]));
    }
  }
  blocks.push(_c('div', { key: "bottom", ref: "bottom", staticClass: ["sentinel"] }, [_vm._v(" ")]));
  return _c('div', { staticClass: ["wrap"] }, [
    _c('div', { staticClass: ["hd"] }, [
      _c('div', { staticClass: ["hd-l"], on: { "click": _vm.tapHeadLeft } }, [
        _c('text', { staticClass: ["hd-lt"] }, [
          _vm._v(_vm._s(_vm.page === 'list' ? '插件' : '返回'))
        ])
      ]),
      _c('text', { staticClass: ["hd-title"] }, [_vm._v(_vm._s(v.title))]),
      _c('div', { staticClass: ["hd-r"], on: { "click": _vm.tapHeadRight } }, [
        _c('text', { staticClass: ["hd-rt"] }, [_vm._v(_vm._s(v.sub))])
      ])
    ]),
    _c('scroller', {
      key: 'sc' + (_vm.scKey || 0),
      ref: "sc",
      staticClass: ["sc"],
      attrs: {
        "scrollDirection": "vertical", "scroll-direction": "vertical",
        "showScrollbar": false, "show-scrollbar": false,
        "overScroll": 24, "over-scroll": 24, "overFling": 60, "over-fling": 60
      },
      on: { "scroll": _vm.onScroll }
    }, [
      _c('div', { staticClass: ["flow"] }, blocks)
    ]),
    (!_vm.follow && _vm.page === 'chat')
      ? _c('div', { staticClass: ["fab"], on: { "click": _vm.tapFootRight } }, [
          _c('text', { staticClass: ["fab-t"] }, [_vm._v("回到底部")])
        ])
      : _vm._e(),
    _c('div', { staticClass: ["ft"] }, [
      _c('div', { staticClass: ["inp"], on: { "click": _vm.tapFootLeft } }, [
        _c('text', { staticClass: v.inpHas ? ["inp-t", "inp-t-on"] : ["inp-t"] }, [_vm._v(_vm._s(v.inp))])
      ]),
      (v.footR) ? _c('div', { staticClass: ["fr"], on: { "click": _vm.tapFootR } }, [
        _c('text', { staticClass: ["fr-t"] }, [_vm._v(_vm._s(v.footR))])
      ]) : _vm._e()
    ])
  ], 1);
  } catch (e) {
    var msg = (e && e.message) || String(e);
    diag('render 抛错: ' + msg + ' | ' + String((e && e.stack) || '').slice(0, 300));
    return _c('div', { staticClass: ["wrap"] }, [
      _c('div', { staticClass: ["hd"] }, [
        _c('text', { staticClass: ["hd-title"] }, [_vm._v("笔上DSH v" + _vm._s(_vm.ver) + " 渲染异常")])
      ]),
      _c('div', { staticClass: ["flow"] }, [
        _c('div', { staticClass: ["sy"] }, [
          _c('text', { staticClass: ["sy-t"] }, [_vm._v(_vm._s(msg))])
        ])
      ])
    ]);
  }
};
DshPen.render._withStripped = true;

/* chips 须由方法供给（模板 _l 直接调方法） */
DshPen.methods.chipList = function () { return activeCommands(); };

/* ---------------- 样式（DSH 网页深色风） ----------------
 * 宽度按 20px 档量化成静态 class（ta/tu=文字宽度，ba/bu=气泡宽度），
 * 避免动态 style 对象（falcon 对 v-bind:style 支持不稳）。 */
var style_0 = { "_": {
  "wrap": { "width": "960px", "height": "266px", "backgroundColor": "#0d1117" },
  "hd": { "position": "absolute", "left": "0px", "top": "0px", "width": "960px", "height": "34px",
          "flexDirection": "row", "alignItems": "center", "paddingLeft": "12px", "paddingRight": "12px",
          "backgroundColor": "#161b22" },
  "hd-l": { "height": "26px", "paddingLeft": "8px", "paddingRight": "8px", "borderRadius": "6px",
            "backgroundColor": "#21262d", "justifyContent": "center", "alignItems": "center" },
  "hd-lt": { "fontSize": "22px", "color": "#58a6ff", "lines": "1" },
  "hd-title": { "fontSize": "23px", "fontWeight": "bold", "color": "#e6edf3", "width": "400px",
                "marginLeft": "12px", "lines": "1", "textOverflow": "ellipsis" },
  "hd-r": { "height": "26px", "paddingLeft": "10px", "paddingRight": "10px", "borderRadius": "6px",
            "backgroundColor": "#21262d", "justifyContent": "center", "alignItems": "center" },
  "hd-rt": { "fontSize": "22px", "color": "#8b949e", "lines": "1" },
  "sc": { "position": "absolute", "left": "0px", "top": "34px", "width": "960px", "height": "194px" },
  "flow": { "width": "960px", "flexDirection": "column", "paddingTop": "8px", "paddingBottom": "10px" },
  "mr": { "width": "960px", "flexDirection": "row", "justifyContent": "flex-start",
          "paddingLeft": "12px", "paddingRight": "12px", "marginBottom": "8px" },
  "mr-me": { "justifyContent": "flex-end" },
  "sy": { "width": "960px", "flexDirection": "row", "justifyContent": "center", "marginBottom": "8px" },
  "sy-t": { "fontSize": "22px", "color": "#7d8590", "lines": "1", "textOverflow": "ellipsis", "width": "900px", "textAlign": "center" },
  "sy-err": { "color": "#f85149" },
  "rw": { "width": "960px", "height": "40px", "flexDirection": "row", "alignItems": "center",
          "paddingLeft": "14px", "paddingRight": "14px", "borderBottomWidth": "1px",
          "borderBottomColor": "#21262d", "backgroundColor:active": "#161b22" },
  "rw-t": { "fontSize": "22px", "color": "#c9d1d9", "width": "780px", "lines": "1", "textOverflow": "ellipsis" },
  "rw-t-on": { "color": "#3fb950" },
  "rw-r": { "fontSize": "22px", "color": "#6e7681", "width": "150px", "textAlign": "right", "lines": "1" },
  "ft": { "position": "absolute", "left": "0px", "bottom": "0px", "width": "960px", "height": "38px",
          "flexDirection": "row", "alignItems": "center", "paddingLeft": "12px", "paddingRight": "12px",
          "backgroundColor": "#161b22" },
  "inp": { "width": "760px", "height": "30px", "borderRadius": "8px", "backgroundColor": "#0d1117",
           "borderWidth": "1px", "borderColor": "#30363d", "justifyContent": "center", "paddingLeft": "10px" },
  "inp-t": { "fontSize": "22px", "color": "#6e7681", "width": "760px", "lines": "1", "textOverflow": "ellipsis" },
  "inp-t-on": { "color": "#e6edf3" },
  "fr": { "height": "32px", "width": "150px", "marginLeft": "10px",
          "borderRadius": "6px", "backgroundColor": "#21262d", "justifyContent": "center", "alignItems": "center" },
  "more": { "width": "960px", "height": "44px", "paddingLeft": "12px", "paddingRight": "12px",
            "paddingTop": "8px", "flexDirection": "row", "justifyContent": "center", "alignItems": "center" },
  "more-t": { "fontSize": "22px", "color": "#58a6ff", "lines": "1", "width": "420px", "textAlign": "center" },
  "fab": { "position": "absolute", "right": "16px", "bottom": "46px", "width": "150px", "height": "38px",
           "zIndex": 50, "borderRadius": "19px", "backgroundColor": "#1f6feb",
           "justifyContent": "center", "alignItems": "center" },
  "fab-t": { "fontSize": "22px", "color": "#ffffff", "lines": "1" },
  "barwrap": { "width": "960px", "height": "26px", "paddingLeft": "12px", "paddingRight": "12px",
               "paddingTop": "8px", "flexDirection": "row", "alignItems": "center" },
  "bar": { "height": "8px", "borderRadius": "4px", "backgroundColor": "#1f6feb" },
  "fr-t": { "fontSize": "22px", "color": "#58a6ff", "lines": "1" },
  "sentinel": { "width": "960px", "height": "1px" }
} };

/* 进度条宽度档位（每 4% 一档，避免动态 style） */
(function () {
  var st0 = style_0['_'];
  var full = 936;   /* 960 - 左右 padding 24 */
  for (var p = 4; p <= 100; p += 4) {
    st0['pb' + p] = { "width": Math.round(full * p / 100) + "px" };
  }
  st0['pb0'] = { "width": "4px" };
})();

/* 宽度档位：文字宽度 = mw，气泡宽度 = mw + 20（左右 padding 各 10） */
(function () {
  var st = style_0['_'];
  for (var mw = W_MIN; mw <= W_MAX; mw += W_STEP) {
    st['ta' + mw] = { "width": mw + "px", "fontSize": FS + "px", "lineHeight": "26px",
                      "height": LINE_H + "px", "color": "#e6edf3", "lines": "1", "textOverflow": "ellipsis" };
    st['tu' + mw] = { "width": mw + "px", "fontSize": FS + "px", "lineHeight": "26px",
                      "height": LINE_H + "px", "color": "#ffffff", "lines": "1", "textOverflow": "ellipsis" };
    st['ba' + (mw + 20)] = { "width": (mw + 20) + "px", "boxSizing": "border-box",
                             "backgroundColor": "#1b222c", "borderRadius": "8px",
                             "paddingLeft": "10px", "paddingRight": "10px",
                             "paddingTop": "5px", "paddingBottom": "6px" };
    st['bu' + (mw + 20)] = { "width": (mw + 20) + "px", "boxSizing": "border-box",
                             "backgroundColor": "#1f6feb", "borderRadius": "8px",
                             "paddingLeft": "10px", "paddingRight": "10px",
                             "paddingTop": "5px", "paddingBottom": "6px" };
  }
})();
DshPen.style = Object.assign({}, style_0['_']);

/* ---------------- 内置插件 ---------------- */
/* 快捷指令：聊天页底部芯片，点按即发送 */
globalThis.__DSHPEN.register({
  id: 'quick-commands',
  name: '快捷指令',
  desc: '常用指令一键发送',
  commands: [
    { label: '继续任务', text: '继续刚才的任务' },
    { label: '总结', text: '用不超过 50 字总结当前对话的结论和待办' },
    { label: '报错分析', text: '找出最近的报错，给出原因和修复建议' },
    { label: '笔端适配', text: '把上一条回复压缩成适合 960x266 小屏阅读的短版本' }
  ]
});
/* 文本精简：显示前剥掉 markdown 修饰，小屏更易读 */
globalThis.__DSHPEN.register({
  id: 'text-slim',
  name: '文本精简',
  desc: '剥除 markdown 符号（** ## ``` 等）便于小屏阅读',
  transform: function (t) {
    return t
      .replace(/```[a-zA-Z0-9]*\n?/g, '〔代码〕')
      .replace(/\*\*([^*]+)\*\*/g, '$1')
      .replace(/\*([^*]+)\*/g, '$1')
      .replace(/^#{1,6}\s+/gm, '')
      .replace(/`([^`]+)`/g, '$1')
      .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1');
  }
});

/* ---------------- 页面装配（dino 同款结构） ---------------- */
/* 单层组件：页面直接承载 DshPen 的 data/methods/render/style（不嵌套子组件，
 * 避免样式注册在组件边界上失效） */
var script = {
  name: 'index',
  data: DshPen.data,
  mounted: DshPen.mounted,
  beforeDestroy: DshPen.beforeDestroy,
  methods: DshPen.methods,
  render: DshPen.render,
  staticRenderFns: [],
  _compiled: true,
  themes: {},
  _scopeId: 'data-v-00d1n002',
  style: Object.assign({}, style_0['_'])
};
script.render._withStripped = true;
var _exports = script;

class BasePage extends $falcon.Page {
  constructor() { super(); }
}
class App extends $falcon.App {
  constructor() { super(); }
  onLaunch(options) {
    super.onLaunch(options);
    this.setViewPort(960);
    $falcon.useDefaultBasePageClass(BasePage);
  }
  onShow() { super.onShow(); }
  onHide() { super.onHide(); }
  onDestroy() { super.onDestroy(); }
}

App.meta = {
  "pages": { "index": "pages/index/index.vue" }
};
App.meta.name = 'dshpen';
App.meta.version = VER;
$falcon.__AppClazz = App;
/* [黑屏修复] 原实现在 fileName 不匹配时返回 null，设备框架实际传入的
 * pageName 是 "--index"（miniapp_cli start --index）/ 可能是页面路径，
 * 于是 __loadPage 里 `PageClass.prototype` 直接抛
 * "cannot read property 'prototype' of null" → 黑屏。
 * 本应用只有 1 个页面，任何 fileName 都返回它即可。 */
$falcon.__loadModuleDefault = async function (fileName) {
  if (App.__pages && App.__pages[fileName]) return App.__pages[fileName];
  return _exports;
};
App.__pages = {};
App.__pages['index'] = _exports;

/* 供 node 侧测试（生产无副作用） */
globalThis.__DSHPEN_UI = {
  DshPen: DshPen, plugins: PLUGINS, activeCommands: activeCommands,
  applyTransforms: applyTransforms, plugToggle: plugToggle,
  cache: {
    ensureDirs: ensureDirs, dirRead: dirRead, dirReadAll: dirReadAll, dirPut: dirPut,
    CACHE_ROOT: CACHE_ROOT, C_CFG: C_CFG, C_IDX: C_IDX, C_SES: C_SES,
    safeName: safeName, fsApi: fsApi
  }
};
