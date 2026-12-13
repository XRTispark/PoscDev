// ===== 随机图 v1.7.9 完整还原 - 页面 =====
import bridge from 'bridge';

class PageRes extends $falcon.Page {
  constructor() { super(); this.falconOnTokens = []; }
  on(n, c) { var t = $falcon.on(n, c); this.falconOnTokens.push([t, n]); return t; }
  off(n, c) { $falcon.off(n, c); }
  release() {
    for (var i = 0; i < this.falconOnTokens.length; i++) {
      try { $falcon.off(this.falconOnTokens[i][1]); } catch (e) {}
    }
    this.falconOnTokens = [];
  }
}
class BasePage extends PageRes {
  constructor() { super(); }
  onLoad(o) {}
  onShow() {}
  onHide() {}
  onUnload() { this.release(); }
  beforeVueInstantiate() {}
}

// ================= 安全转字符串 =================
function safeStr(v) {
  if (v === null || v === undefined) return '';
  if (typeof v === 'string') return v;
  try { return JSON.stringify(v); } catch (e) { return '' + v; }
}

// ================= HTTP 返回解包 =================
function unwrapHttp(r) {
  var body = r;
  for (var depth = 0; depth < 4; depth++) {
    if (body === null || body === undefined) return '';
    if (typeof body === 'string') return body;
    if (typeof body !== 'object') return '' + body;

    var next = null;
    var keys = ['result', 'data', 'body', 'text', 'content'];
    for (var i = 0; i < keys.length; i++) {
      var v = body[keys[i]];
      if (v !== undefined && v !== null) { next = v; break; }
    }
    if (next === null) {
      try { return JSON.stringify(body); } catch (e) { return '' + body; }
    }
    body = next;
  }
  return typeof body === 'string' ? body : JSON.stringify(body);
}

// ============ downloadFile 返回值解析 ============
// 设备 http.downloadFile 返回 QuickJS 原生对象，JSON.stringify 可能抛异常；
// 绝不能先转字符串再 JSON.parse（会退化成 "[object Object]"），必须直接读对象字段。
function cachePathOf(v) {
  var cur = v;
  for (var d = 0; d < 6; d++) {
    if (cur === null || cur === undefined) return '';
    if (typeof cur === 'string') {
      var s = cur.replace(/^\s+|\s+$/g, '');
      if (s === '[object Object]' || s === 'undefined' || s === 'null' || s === '') return '';
      var c = s.charAt(0);
      // 字符串本身可能是一段 JSON：{"result":"/.../cache/lru/<hash>"}
      if (c === '{' || c === '[') {
        try { cur = JSON.parse(s); continue; } catch (e) { return s; }
      }
      return s;
    }
    if (typeof cur !== 'object') return '';
    var keys = ['result', 'data', 'body', 'text', 'content', 'path', 'filePath', 'savePath', 'file'];
    var picked = null;
    for (var i = 0; i < keys.length; i++) {
      var x = null;
      try { x = cur[keys[i]]; } catch (e) { x = null; }
      if (x !== undefined && x !== null && x !== '' && x !== false) { picked = x; break; }
    }
    if (picked === null) {
      // 常见字段都没有：扫一遍可枚举属性，找第一个像本地绝对路径的字符串
      var kk = [];
      try { for (var k in cur) { kk.push(k); } } catch (e) {}
      for (var j = 0; j < kk.length && j < 20; j++) {
        var yv = null;
        try { yv = cur[kk[j]]; } catch (e) { yv = null; }
        if (typeof yv === 'string' && yv.indexOf('/') === 0) { picked = yv; break; }
      }
    }
    if (picked === null) return '';
    cur = picked;
  }
  var out = (typeof cur === 'string') ? cur : '';
  return out.replace(/^\s+|\s+$/g, '');
}

function isGoodCache(p) {
  if (!p || typeof p !== 'string') return false;
  if (p.indexOf('/') !== 0) return false;                 // 必须是本地绝对路径
  if (p.indexOf('[object') >= 0 || p.indexOf('undefined') >= 0 || p.indexOf(' ') >= 0) return false;
  if (p.length < 8 || p.length > 512) return false;
  return true;
}

function describeDownload(v) {
  try {
    if (v === null) return 'null';
    if (v === undefined) return 'undefined';
    var t = typeof v;
    if (t === 'string') return 'string(' + v.length + ')=' + v.slice(0, 140);
    if (t !== 'object') return t + '(' + v + ')';
    var fields = [];
    var keys = ['result', 'data', 'body', 'text', 'content', 'path', 'filePath', 'savePath', 'file', 'url'];
    for (var i = 0; i < keys.length; i++) {
      var x = null;
      try { x = v[keys[i]]; } catch (e) { x = null; }
      if (x !== undefined && x !== null) {
        fields.push(keys[i] + '=' + (typeof x === 'object' ? '<obj>' : ('' + x).slice(0, 90)));
      }
    }
    var all = [];
    try { for (var k in v) { all.push(k); } } catch (e) { all.push('<for-in throw>'); }
    var js = '';
    try { js = JSON.stringify(v); } catch (e) { js = '<stringify throw>'; }
    return 'object keys=[' + all.slice(0, 16).join(',') + '] fields={' + fields.join(', ') +
      '} json=' + (js || '').slice(0, 180);
  } catch (e) { return '<describe throw ' + e + '>'; }
}

// ================= 图片源定义 =================
// 以 v1.7.9 的 5 个源为底，补进官方 2.15.6 的四类能力：
//   Bing 每日 / 关键词搜索（Bing·360·二次元）/ 动图（Bing·二次元·猫猫）/ 自定义接口
// 直出类站点（xjh/paugram/alcy/dmoe/mtyqx/btstu/picsum）合并为一个「直出」标签，
// 用「图片来源」切换 —— 这是 2.15.6 的做法（一个 ACG 壁纸源 + 图片来源下拉）。

// 直出图源表：key -> endpoint
var DIRECT_MAP = {
  'xjh': 'https://img.xjh.me/random_img.php?type=bg&ctype=acg&return=302',
  'paugram': 'https://api.paugram.com/wallpaper/',
  'alcy': 'https://t.alcy.cc/pc',
  'dmoe': 'https://www.dmoe.cc/random.php',
  'mtyqx': 'https://api.mtyqx.cn/api/random.php',
  'btstu-dm': 'http://api.btstu.cn/sjbz/?lx=dongman',
  'btstu-moe': 'http://api.btstu.cn/sjbz/?lx=moe',
  'picsum': 'https://picsum.photos/1920/1080'
};

// 搜索端点（2.15.6 atom 837/840/846 逐字对应）
var SEARCH_EP = {
  bing: 'https://cn.bing.com/images/async?q=',
  so360: 'https://image.so.com/j?q=',
  booru: 'https://safebooru.org/index.php?page=dapi&s=post&q=index&tags='
};

var SOURCES = [
  {
    id: 'lolicon',
    name: 'Lolicon',
    short: 'Lolicon',
    desc: 'Pixiv 随机插画（可按标签筛选）',
    endpoint: 'https://api.lolicon.app/setu/v2',
    type: 'json',
    options: [
      {
        key: 'tag', label: '标签筛选', type: 'input',
        placeholder: '留空=全随机，如 白丝|猫耳',
        hint: '同参数内 | 表示 OR'
      },
      {
        key: 'size', label: '图片尺寸', type: 'select',
        items: [
          { value: 'small', label: '小图' },
          { value: 'regular', label: '常规' },
          { value: 'original', label: '原图' }
        ]
      },
      {
        key: 'r18', label: '分级', type: 'select',
        items: [
          { value: '0', label: '仅 SFW' },
          { value: '1', label: '仅 R18' },
          { value: '2', label: '不限' }
        ]
      }
    ]
  },
  {
    id: 'bing',
    name: 'Bing 每日',
    short: 'Bing',
    desc: 'Bing 官方每日壁纸（最近 8 天轮换）',
    endpoint: 'https://www.bing.com/HPImageArchive.aspx',
    type: 'bing',
    options: [
      {
        key: 'bingDay', label: '日期', type: 'select',
        items: [
          { value: 'random', label: '最近 8 天' },
          { value: 'today', label: '只看今天' }
        ]
      }
    ]
  },
  {
    id: 'search',
    name: '搜索',
    short: '搜索',
    desc: '关键词搜索：Bing / 360 / 二次元',
    type: 'search',
    options: [
      {
        key: 'sSite', label: '搜索站点', type: 'select',
        items: [
          { value: 'bing', label: 'Bing' },
          { value: 'so360', label: '360' },
          { value: 'booru', label: '二次元' }
        ]
      },
      {
        key: 'sKey', label: '关键词', type: 'input',
        placeholder: '如 风景 / 猫 / landscape'
      },
      {
        key: 'sView', label: '展示方式', type: 'select',
        items: [
          { value: 'grid', label: '多图选择' },
          { value: 'single', label: '单张轮换' }
        ]
      }
    ]
  },
  {
    id: 'gif',
    name: '动图',
    short: '动图',
    desc: 'GIF 动图（Bing / 二次元反应 / 猫猫）',
    type: 'gif',
    options: [
      {
        key: 'gSrc', label: '动图来源', type: 'select',
        items: [
          { value: 'bing', label: 'Bing' },
          { value: 'otaku', label: '二次元' },
          { value: 'cat', label: '猫猫' }
        ]
      },
      {
        key: 'gType', label: '反应类型', type: 'select',
        items: [
          { value: 'hug', label: '抱抱' },
          { value: 'cuddle', label: '贴贴' },
          { value: 'kiss', label: '亲亲' },
          { value: 'pat', label: '摸摸' },
          { value: 'dance', label: '跳舞' },
          { value: 'happy', label: '开心' },
          { value: 'blush', label: '害羞' },
          { value: 'cry', label: '哭' },
          { value: 'sleep', label: '睡觉' },
          { value: 'wink', label: '眨眼' }
        ]
      },
      {
        key: 'gKey', label: '关键词', type: 'input',
        placeholder: '留空=按类型随机'
      }
    ]
  },
  {
    id: 'custom',
    name: '自定义',
    short: '自定义',
    desc: '图片直链、网页或返回图片地址的接口',
    type: 'custom',
    options: [
      {
        key: 'cUrl', label: '接口 URL', type: 'input',
        placeholder: 'https://example.com/random.jpg'
      },
      {
        key: 'cBust', label: '破缓存', type: 'select',
        items: [
          { value: '0', label: '不加' },
          { value: '1', label: '加时间戳' }
        ]
      }
    ]
  },
  {
    id: 'direct',
    name: '直出',
    short: '直出',
    desc: '直连上游图站（每次都是新图）',
    type: 'img',
    options: [
      {
        key: 'pick', label: '图片来源', type: 'select',
        items: [
          { value: 'xjh', label: 'xjh ACG' },
          { value: 'paugram', label: 'paugram' },
          { value: 'alcy', label: 'alcy' },
          { value: 'dmoe', label: 'DMoe' },
          { value: 'mtyqx', label: 'Mtyqx' },
          { value: 'btstu-dm', label: 'BT 动漫' },
          { value: 'btstu-moe', label: 'BT 萌系' },
          { value: 'picsum', label: 'Picsum' }
        ]
      }
    ]
  },
  {
    id: 'yuki',
    name: 'Yuki',
    short: 'Yuki',
    desc: '随机 Pixiv 插画（含作品信息）· 接口必须带 type=json',
    endpoint: 'https://pixiv.yuki.sh/api/recommend',
    type: 'json',
    options: [
      {
        key: 'size', label: '图片尺寸', type: 'select',
        items: [
          { value: 'regular', label: '常规' },
          { value: 'small', label: '小图' },
          { value: 'original', label: '原图' }
        ]
      },
      {
        key: 'proxy', label: '代理域名', type: 'input',
        placeholder: '如 i.pixiv.re'
      }
    ]
  }
];

// 每个源的默认配置（applySource 用它补齐，避免跨源脏值）
var CFG_DEFAULT = {
  lolicon: { size: 'small', proxy: 'i.pixiv.re', tag: '', r18: '0' },
  bing: { bingDay: 'random' },
  search: { sSite: 'bing', sKey: '', sView: 'grid' },
  gif: { gSrc: 'otaku', gType: 'hug', gKey: '' },
  custom: { cUrl: '', cBust: '0' },
  direct: { pick: 'xjh' },
  yuki: { size: 'small', proxy: 'i.pixiv.re' }
};

// 帮助文案
var HELP_LINES = [
  'Lolicon：JSON 接口，先拿标题/作者/PID/标签再显示图片；「小图」约 40KB，跨境线可秒开。',
  'Bing 每日：官方每日壁纸，最近 8 天轮换，默认不重复。',
  '搜索：关键词搜图，Bing / 360 / 二次元（safebooru）。「多图选择」会弹出结果墙，可勾选批量保存。',
  '动图：Bing 动图、二次元反应（nekos / otakugifs）、猫猫（thecatapi），只返回 GIF。',
  '自定义：可填图片直链或普通网页地址；网页会抓 og:image / img 等标签。纯脚本渲染的页面取不到图。',
  '直出：服务端直接跳到一张完整尺寸的图，没有作者信息。',
  '点图片进全屏，可双指或 ± 放大 1-8 倍；相册里也能放大看本地图。',
  '保存目录固定为 /userdisk/Favorite/Pictures，相册同时扫描 /userdisk/Pictures。'
];

// 自定义相册目录：保存的图片落到这里，相册也从这里读取（参考 loli 的 /userdisk/Pictures 相册）
var ALBUM_DIR = '/userdisk/Favorite/Pictures';
// 系统相册目录：一并纳入相册，方便查看以前保存的图
var SYS_PIC_DIR = '/userdisk/Pictures';
// 兼容旧字段，保存目录已固定为 ALBUM_DIR，不再轮转
var SAVE_DIRS = [ALBUM_DIR];

// ================= 组件 =================
var script = {
  name: 'index',

  data: function () {
    return {
      // --- 源 ---
      sources: SOURCES,
      sourceIds: ['lolicon', 'bing', 'search', 'gif', 'custom', 'direct', 'yuki'],
      curIdx: 0,
      cfgMap: {},
      // 默认 small：设备跨境线约 10KB/s，regular(master1200) 约 600KB 会超时不显示
      curCfg: { size: 'small', proxy: 'i.pixiv.re', tag: '', r18: '0' },

      // --- 图片 ---
      imgUrl: '',
      imgMeta: '',
      imgHint: '点击「获取图片」开始',
      // 变化 key：falcon 的 image 组件不响应 attrs.src 变化，
      // 必须让 VNode 的 key 变化才会销毁重建、重新下载图片。
      imgKey: 0,
      // 请求序号：作废迟到的旧异步回调，避免切源后旧结果覆盖新图
      reqSeq: 0,
      loadTimer: null,
      remoteUrl: '',
      bigUrl: '',
      bigPath: '',
      thumbPath: '',
      fallbackUrl: '',
      fellBack: false,
      loading: false,
      busy: false,

      // --- 计时 ---
      timer: null,
      t0: 0,
      localMs: 0,
      durHist: [],
      durBigHist: [],
      etaMs: 0,
      waitText: '',
      waitSec: 0,
      waiting: false,

      // --- 大图升级 ---
      upgrading: false,
      bigShown: false,
      pendingThumb: '',
      pendingBig: '',

      // --- 搜索（多图选择）---
      searchResults: [],       // [{thumb, full, label}]
      searchShow: false,       // 结果墙浮层
      searchBusy: false,
      searchSel: {},           // 勾选 index -> true
      searchPick: false,       // 是否处于多选模式
      searchSaveBusy: false,
      searchSaveText: '',

      // --- 动图 ---
      gifDownloading: false,

      // --- 自定义接口 ---
      customCands: [],         // 网页里解析出的候选图片
      customPos: 0,
      customMsg: '',

      // --- Bing 每日不重复 ---
      bingSeen: [],
      bingSeenDay: '',

      // --- 保存 ---
      saveDir: ALBUM_DIR,
      saveDirName: 'Pictures',
      picture: false,
      saveAsk: false,
      saveAfterBig: false,
      mixSeq: 0,

      // --- 全屏 ---
      fullscreen: false,
      fsScale: 1,
      fsX: 0,
      fsY: 0,
      fsTimer: null,
      fsDrag: null,
      fsSuppress: false,        // 滑动后抑制紧跟的 click（否则一滑就退出预览）
      fsMoved: false,           // 本次触摸是否真的移动过（位移阈值）
      fsLastMove: 0,            // 最近一次「有滑动」的 touchend 时间戳（兜住迟到 >300ms 的合成 click）
      fsStartX: 0,              // 本次触摸起点（touchend 时用来兜底判定"滑过"）
      fsStartY: 0,
      fsStartSet: false,        // 本次手势是否真的收到过 touchstart（没收到就不能用起点兜底）
      fsStartT: 0,              // 本次手势起始时间（区分"轻点关闭"与"长按/拖动"）
      fsSawTouch: false,        // 本设备是否派发过 touch 事件（有 touch 就不再让 click 关闭预览）
      fsOpenT: 0,               // 预览打开时刻（刚打开的 500ms 内吞掉一切 click，防止开图那一下的 click 立刻把它关掉）
      fsZoomText: '100%',
      fsCanIn: true,
      fsCanOut: true,
      fsCanvasStyle: '',

      // --- 帮助 ---
      helpShow: false,
      helpLines: HELP_LINES,
      noticeLines: [],

      // --- 相册 ---
      galleryShow: false,
      galleryList: [],        // [{name, path, size}]
      galleryIdx: 0,
      galleryBusy: false,
      galleryMsg: '',
      gallerySrc: '',         // file:// / data:image/...;base64, / base64://
      galleryKey: 0,          // 换图必须换 key
      galleryLoadState: '',   // pending | ok
      galleryStage: 0,        // 0=file:// 1=data: 2=base64://（三种都能用，file 最稳 → 排首位）
      galleryB64: '',         // 缓存当前图的 base64，避免重复读
      galleryDelAsk: false,
      galleryZoom: 1,         // 相册图片放大 1-8x
      galleryX: 0,            // 放大后平移
      galleryY: 0,
      galleryDrag: null,

      // --- 编辑 ---
      editingKey: '',
      lastSavePath: '',
      fitMode: 'contain'
    };
  },

  computed: {
    curSource: function () { return this.sources[this.curIdx]; }
  },

  created: function () {
    console.warn('[RP] created');
    // IME 句柄（不加进 data：Vue 不代理下划线开头的字段，赋值仍有效且不参与渲染）
    this._gm = null;
    this._gmWaiters = null;
    this._imeOn = null;
    this._imeUuid = null;
    this.fsSupTimer = null;
    this.loadAll();
  },

  beforeDestroy: function () {
    if (this.timer) { clearInterval(this.timer); this.timer = null; }
    if (this.fsTimer) { clearTimeout(this.fsTimer); this.fsTimer = null; }
    if (this.fsSupTimer) { clearTimeout(this.fsSupTimer); this.fsSupTimer = null; }
    if (this.loadTimer) { clearTimeout(this.loadTimer); this.loadTimer = null; }
    // 卸掉 IME 监听，避免多次进出页面重复注册
    try {
      var gm = this._gm || this.getGMSync();
      if (gm && this._imeOn && gm.textEditFinished && gm.textEditFinished.off) {
        gm.textEditFinished.off(this._imeOn);
      }
    } catch (e) {}
    this._imeOn = null;
  },

  mounted: function () {
    var self = this;
    console.warn('[RP] mounted, source=' + this.curSource.id);
    var self0 = this;
    setTimeout(function () {
      try { self0.probeBridge(); } catch (e) { console.warn('[RP] probeBridge 崩溃: ' + e); }
    }, 2500);

    // 首屏延迟取图，避免和渲染竞争
    setTimeout(function () {
      if (!self.imgUrl && !self.busy) self.fetchImage();
    }, 600);
  },

  methods: {
    // ============ 配置 ============
    loadAll: function () {
      var self = this;
      // 读存储
      this.storageGet('cfgMap', function (v) {
        if (v) { try { self.cfgMap = JSON.parse(v); } catch (e) {} }
        self.applySource();
      });
      this.storageGet('saveDirName', function (v) {
        // 目录已固定为自定义相册目录，忽略旧存储值
        self.saveDirName = ALBUM_DIR.split('/').pop();
        self.saveDir = ALBUM_DIR;
      });
      this.storageGet('durHist', function (v) {
        if (v) { try { self.durHist = JSON.parse(v) || []; } catch (e) {} }
      });
      this.storageGet('durBigHist', function (v) {
        if (v) { try { self.durBigHist = JSON.parse(v) || []; } catch (e) {} }
      });
    },

    // 保存目录固定为自定义相册目录；相册同时扫描系统相册目录
    dirOf: function (name) {
      return ALBUM_DIR;
    },

    persist: function () {
      var self = this;
      this.storageSet('cfgMap', JSON.stringify(this.cfgMap));
      this.storageSet('saveDirName', this.saveDirName);
      this.storageSet('durHist', JSON.stringify(this.durHist.slice(-20)));
      this.storageSet('durBigHist', JSON.stringify(this.durBigHist.slice(-20)));
    },

    applySource: function () {
      var id = this.curSource.id;
      var cfg = this.cfgMap[id];
      if (!cfg || typeof cfg !== 'object') {
        cfg = {};
        this.cfgMap[id] = cfg;
      }
      // 用该源的默认表补齐缺失键（各源选项键不同，不能共用一份默认值）
      var def = CFG_DEFAULT[id] || {};
      for (var k in def) {
        if (def.hasOwnProperty(k) && cfg[k] === undefined) cfg[k] = def[k];
      }
      this.curCfg = cfg;
      console.warn('[RP] applySource ' + id + ' ' + JSON.stringify(cfg));
    },

    loadDur: function () {
      return this.durHist.length > 0;
    },

    // ============ 源切换 ============
    switchSource: function (i) {
      // 不再被 busy 挡住：切源永远允许，让新的请求作废旧的。
      if (i === this.curIdx) {
        // 点当前标签也视为刷新
        this.fetchImage();
        return;
      }
      this.curIdx = i;
      this.applySource();
      console.warn('[RP] switch -> ' + this.curSource.id);
      this.fetchImage();
    },

    shortName: function (s) { return s.short || s.name; },

    tabClass: function (i) {
      return i === this.curIdx ? ['tab', 'tabOn'] : ['tab', 'tabOff'];
    },

    optClass: function (k, v) {
      var cur = this.curCfg[k];
      return ('' + cur) === ('' + v) ? ['opt', 'optOn'] : ['opt', 'optOff'];
    },

    optTextClass: function (k, v) {
      var cur = this.curCfg[k];
      return ('' + cur) === ('' + v) ? ['opt-text', 'optTextOn'] : ['opt-text', 'optTextOff'];
    },

    pickOption: function (k, v) {
      // 整体换对象：Vue 2 侦测不到 this.curCfg[k]=v 这种"新增属性"赋值
      var nc = {};
      for (var kk in this.curCfg) {
        if (this.curCfg.hasOwnProperty(kk)) nc[kk] = this.curCfg[kk];
      }
      nc[k] = v;
      this.curCfg = nc;
      this.cfgMap[this.curSource.id] = nc;
      this.persist();
      console.warn('[RP] opt ' + k + '=' + v);
    },

    // ============ 系统输入法（IME） ============
    // 本设备 QuickJS 里没有 $npage.startTextEdit（旧代码调它必然静默失败）。
    // 可用入口是原生 global 模块：startTextEdit(json) -> uuid，
    // 结果经 textEditFinished 事件回调 (uuid, jsonData)。
    //
    // 取模块的方式很重要：**主路径必须是动态 import('global')**。
    // 官方 2.15.6 的原子表里有 race / import-timeout / '[RP] compat no fs: ' /
    // '[RP] compat no global: '，正是「动态 import + 超时竞速 + 逐级回落」的痕迹；
    // 而字节码模块里 require 不保证存在（doc §十·八·六 实测 require('fs') 链全失败），
    // 所以 require 只能当兜底，不能当唯一入口。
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

    // 同步兜底：require / 裸标识符 globalModule / 全局对象上的 Global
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
      // 最后一条：直接看全局对象。本设备把 Global 挂在 globalThis 上
      // （keyboard 模块用它，dsh 的诊断日志也打印过 global=[...]）。
      try {
        if (typeof globalThis !== 'undefined' && globalThis) {
          var g2 = this.gmFromModule(globalThis);
          if (g2) return g2;
        }
      } catch (e4) {}
      return null;
    },

    // 异步取句柄：已缓存直接回调；否则并发合并成一次 import，1.8s 超时回落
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
          console.warn('[RP] import global timeout');
          finish(self.getGMSync());
        }, 1800);
      } catch (e2) {}

      var clearT = function () {
        if (timer) { clearTimeout(timer); timer = null; }
      };

      try {
        var p = import('global');
        if (p && typeof p.then === 'function') {
          p.then(function (m) {
            clearT();
            var gm = self.gmFromModule(m) || self.getGMSync();
            if (!gm) console.warn('[RP] import global: no startTextEdit');
            finish(gm);
          })['catch'](function (e) {
            clearT();
            console.warn('[RP] import global fail ' + e);
            finish(self.getGMSync());
          });
        } else {
          clearT();
          finish(this.gmFromModule(p) || this.getGMSync());
        }
      } catch (e4) {
        clearT();
        console.warn('[RP] import global throw ' + e4);
        finish(this.getGMSync());
      }
    },

    imeRegister: function (gmIn) {
      var self = this;
      if (this._imeOn) return this._imeOn;
      var gm = gmIn || this._gm || this.getGMSync();
      if (!gm || typeof gm.textEditFinished === 'undefined' || !gm.textEditFinished) {
        console.warn('[RP] ime no textEditFinished');
        return null;
      }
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
          if (!res.editConfirmed) { console.warn('[RP] ime cancel'); return; }
          var text = (res.text === undefined || res.text === null) ? '' : ('' + res.text);
          // 必须整体换对象再赋值：Vue 2 无法侦测"新增属性"，直接 curCfg[key]=text
          // 首次编辑（比如 proxy 还没写入过）时界面不会刷新。
          var nc = {};
          for (var kk in self.curCfg) {
            if (self.curCfg.hasOwnProperty(kk)) nc[kk] = self.curCfg[kk];
          }
          nc[key] = text;
          self.curCfg = nc;
          self.cfgMap[self.curSource.id] = nc;
          self.persist();
          console.warn('[RP] ime ok ' + key + '=' + text);
        } catch (e) {
          console.warn('[RP] ime cb err ' + e);
        }
      };
      try { gm.textEditFinished.on(this._imeOn); } catch (e) {
        console.warn('[RP] ime on fail ' + e);
        this._imeOn = null;
        return null;
      }
      return this._imeOn;
    },

    editField: function (k) {
      var self = this;
      var cur = '' + (this.curCfg[k] || '');
      // 打开输入法这一步是异步的（模块可能要靠动态 import 才拿得到），
      // 拿到句柄、注册好监听之后才真正 startTextEdit。
      this.ensureGM(function (gm) {
        if (gm && typeof gm.startTextEdit === 'function') {
          // 没有 textEditFinished 就拿不到用户输入的结果，硬起编辑只会让
          // editingKey 卡住、文字永远回填不了 —— 这种情况直接走兜底提示。
          if (!self.imeRegister(gm)) {
            console.warn('[RP] ime no textEditFinished, abort');
            self.editFieldLegacy(k, cur);
            return;
          }
          try {
            self.editingKey = k;
            self._imeUuid = gm.startTextEdit(JSON.stringify({
              text: cur,
              placeholder: '请输入',
              autofocus: true,
              maxlength: 200,
              showCursor: true,
              inputType: 'ZhCNPreferred',
              multiLinesEditVisible: false,
              enterButtonText: '确认'
            }));
            if (!self._imeUuid) { self.editingKey = ''; console.warn('[RP] ime no uuid'); }
            else { console.warn('[RP] ime open ' + k + ' uuid=' + self._imeUuid); return; }
          } catch (e) {
            self.editingKey = '';
            console.warn('[RP] ime start fail ' + e);
          }
        }
        self.editFieldLegacy(k, cur);
      });
    },

    // 兜底：老接口（本设备基本不存在，仅作兼容）
    editFieldLegacy: function (k, cur) {
      try {
        if (this.$npage && this.$npage.startTextEdit) {
          this.editingKey = k;
          this.$npage.startTextEdit({
            text: cur,
            inputType: 'ZhCnPreferred',
            enterButtonText: '确定'
          });
          return;
        }
      } catch (e) {
        console.warn('[RP] startTextEdit fail ' + e);
      }
      this.imgHint = '本机无法调起系统输入法，请用「内置接口」或先切换其它图源';
      console.warn('[RP] ime unavailable');
    },

    // ============ 计时 ============
    startWait: function () {
      var self = this;
      this.t0 = Date.now();
      this.waiting = true;
      this.waitSec = 0;
      this.waitText = '已等 0s';
      if (this.timer) clearInterval(this.timer);
      this.timer = setInterval(function () {
        self.waitSec = Math.floor((Date.now() - self.t0) / 1000);
        self.maybeStopWait();
      }, 1000);
    },

    stopWait: function () {
      if (this.timer) { clearInterval(this.timer); this.timer = null; }
      this.waiting = false;
      if (this.t0) this.localMs = Date.now() - this.t0;
    },

    recordDur: function (big) {
      var arr = big ? this.durBigHist : this.durHist;
      arr.push(this.localMs);
      if (arr.length > 20) arr.shift();
      this.persist();
    },

    maybeStopWait: function () {
      var self = this;
      var base = this.waitSec + 's';
      var txt = '已等 ' + base;
      if (this.durHist.length > 0) {
        var sum = 0;
        for (var i = 0; i < this.durHist.length; i++) sum += this.durHist[i];
        var avg = Math.round(sum / this.durHist.length / 1000);
        var left = avg - this.waitSec;
        this.etaMs = avg * 1000;
        txt += ' · 预计还需 ' + (left > 0 ? left : 0) + 's';
      } else {
        txt += ' · 首次取图，暂无历史可估';
      }
      this.waitText = txt;
    },

    // ============ 取图 ============
    fetchImage: function () {
      var self = this;
      var src = this.curSource;
      // 每次请求分配序号：迟到的旧异步回调一律作废，避免切源后旧结果覆盖新图。
      var seq = ++this.reqSeq;

      // 关键修复：设备上的 falcon image 组件会复用 VNode，不响应 attrs.src 变化，
      // 表现为「切源/刷新后画面仍是第一张图」。先清空旧图并完成一次渲染，
      // 再配合 imgKey 变化强制销毁重建组件。
      this.imgUrl = '';
      this.imgKey++;
      this.busy = true;
      this.loading = true;
      this.bigShown = false;
      this.upgrading = false;
      this.fellBack = false;
      this.imgMeta = '';
      this.noticeLines = [];
      this.startWait();
      this.armLoadTimeout(seq);

      console.warn('[RP] fetch #' + seq + ' ' + src.id + ' type=' + src.type);

      if (src.type === 'json') {
        this.fetchJson(src, seq);
      } else if (src.type === 'bing') {
        this.fetchBing(src, seq);
      } else if (src.type === 'search') {
        this.fetchSearch(src, seq);
      } else if (src.type === 'gif') {
        this.fetchGif(src, seq);
      } else if (src.type === 'custom') {
        this.fetchCustom(src, seq);
      } else {
        this.fetchImg(src, seq);
      }
    },

    // 失败统一出口：释放 busy 并给出可读提示
    failSrc: function (seq, msg) {
      if (seq !== this.reqSeq) return;
      this.customMsg = msg || '';
      this.onImgError(msg || '');
    },

    // image 组件在弱网下可能既不触发 load 也不触发 error（大图下载超时），
    // 会让 busy 永久为 true、所有「刷新/切源」被挡住。兜底释放并给提示。
    armLoadTimeout: function (seq) {
      var self = this;
      if (this.loadTimer) { clearTimeout(this.loadTimer); this.loadTimer = null; }
      this.loadTimer = setTimeout(function () {
        self.loadTimer = null;
        if (seq !== self.reqSeq) return;
        if (!self.loading && !self.busy) return;
        console.warn('[RP] img timeout #' + seq + ' url=' + self.imgUrl.slice(0, 80));
        self.loading = false;
        self.busy = false;
        self.stopWait();
        self.imgHint = '图片加载超时，点「获取图片」重试';
      }, 25000);
    },

    fetchJson: function (src, seq) {
      var self = this;
      var url = this.buildUrl(src);

      this.httpGet(url).then(function (txt) {
        if (seq !== self.reqSeq) { console.warn('[RP] json stale #' + seq); return; }
        console.warn('[RP] json ok len=' + txt.length);
        var info = self.parseJson(src.id, txt);
        if (!info || !info.url) {
          self.onImgError('未解析出图片');
          return;
        }
        self.imgMeta = info.meta || '';
        if (info.notice) self.noticeLines = [info.notice];
        self.setImg(info.url, src.name);
      })['catch'](function (e) {
        if (seq !== self.reqSeq) return;
        console.warn('[RP] json fail ' + e);
        self.onImgError('' + e);
      });
    },

    fetchImg: function (src, seq) {
      var self = this;
      // 「直出」源没有固定 endpoint，按 curCfg.pick 从表里取
      var base = src.endpoint;
      if (src.id === 'direct') {
        var pick = (this.curCfg && this.curCfg.pick) || 'xjh';
        base = DIRECT_MAP[pick] || DIRECT_MAP['xjh'];
      }
      var url = this.proxyUrl(base);
      // 直出源 endpoint 是固定 URL，刷新时 URL 不变会被缓存命中，
      // 表现为「刷新无效」。加时间戳参数让每次都是新 URL。
      url += (url.indexOf('?') >= 0 ? '&' : '?') + '_rp=' + Date.now() + '_' + seq;
      console.warn('[RP] direct #' + seq + ' ' + url);
      // 跨一个 tick 再设值，确保「清空 -> 重建」的中间态确实渲染出去。
      var fire = function () {
        if (seq !== self.reqSeq) return;
        self.setImg(url, src.name);
      };
      try { setTimeout(fire, 60); } catch (e) { fire(); }
    },

    buildUrl: function (src) {
      var url = src.endpoint;
      var cfg = this.curCfg;
      var parts = [];

      if (src.id === 'yuki') {
        // 必须带 type=json：省略 type 时 yuki 会 302 跳到图片本身，
        // 我们拿到的是二进制而不是 JSON，parseJson 必然失败（表现为「解析失败」）。
        parts.push('type=json');
        parts.push('size=' + encodeURIComponent(cfg.size || 'regular'));
        // proxy 决定 urls.* 里返回的域名。传 i.pixiv.re 时直连 pixiv 反代，
        // 不传则回落到 pixiv.yuki.sh/image/ 同站代理（同站免鉴权，但跨境更慢）。
        var px = cfg.proxy || 'i.pixiv.re';
        parts.push('proxy=' + encodeURIComponent(px));
        // 每次刷新要换图，接口侧按 URL 缓存会一直给同一张
        parts.push('_rp=' + Date.now() + '_' + this.reqSeq);
      } else if (src.id === 'lolicon') {
        if (cfg.tag) parts.push('tag=' + encodeURIComponent(cfg.tag));
        if (cfg.r18) parts.push('r18=' + encodeURIComponent(cfg.r18));
        // size 决定 urls 里返回哪一档；small 约 40KB，跨境线可秒开
        parts.push('size=' + encodeURIComponent(cfg.size || 'small'));
        parts.push('num=1');
        // 接口结果也加扰动，避免 http 层缓存同一张图
        parts.push('_rp=' + Date.now() + '_' + this.reqSeq);
      }
      if (parts.length === 0) return url;
      return url + (url.indexOf('?') >= 0 ? '&' : '?') + parts.join('&');
    },

    // ============ Bing 每日 ============
    // 官方接口：format=js&idx=<0..7>&n=1&mkt=zh-CN
    // 返回 images[0].urlbase 为 /th?id=OHR.xxx，拼上 www.bing.com 即原图（1920x1080）。
    fetchBing: function (src, seq) {
      var self = this;
      var cfg = this.curCfg || {};
      var idx = 0;
      if (cfg.bingDay !== 'today') {
        // 轮换：避开最近取过的，最多记 8 个
        var today = new Date().toISOString().slice(0, 10);
        if (this.bingSeenDay !== today) { this.bingSeen = []; this.bingSeenDay = today; }
        var tries = 0;
        do {
          idx = Math.floor(Math.random() * 8);
          tries++;
        } while (this.bingSeen.indexOf(idx) >= 0 && this.bingSeen.length < 8 && tries < 40);
        this.bingSeen.push(idx);
        if (this.bingSeen.length > 8) this.bingSeen.shift();
      }
      var url = 'https://www.bing.com/HPImageArchive.aspx?format=js&idx=' + idx +
        '&n=1&mkt=zh-CN&_t=' + Date.now();
      console.warn('[RP] bing idx=' + idx + ' ' + url);

      this.httpGet(url).then(function (txt) {
        if (seq !== self.reqSeq) return;
        var obj = null;
        try { obj = JSON.parse(txt); } catch (e) { console.warn('[RP] bing not-json'); }
        if (!obj || !obj.images || !obj.images.length) {
          self.failSrc(seq, 'Bing 每日接口没返回数据');
          return;
        }
        var im = obj.images[0];
        var full = im.url ? ('https://www.bing.com' + im.url) : '';
        if (!full && im.urlbase) full = 'https://www.bing.com' + im.urlbase + '_1920x1080.jpg';
        if (!full) { self.failSrc(seq, '未解析到图片地址'); return; }
        var meta = [];
        if (im.title) meta.push(im.title);
        if (im.copyright) meta.push('© ' + im.copyright.replace(/\(.*?\)/g, '').replace(/\s+/g, ' ').slice(0, 60));
        if (im.startdate) {
          var d = im.startdate;
          meta.push(d.slice(0, 4) + '-' + d.slice(4, 6) + '-' + d.slice(6, 8));
        }
        self.imgMeta = meta.join(' · ');
        self.setImg(full, 'Bing 每日');
      })['catch'](function (e) {
        self.failSrc(seq, 'Bing 每日请求失败：' + e);
      });
    },

    // ============ 关键词搜索 ============
    // 三个站点返回结构完全不同，解析后统一成 [{thumb, full, label}]
    fetchSearch: function (src, seq) {
      var self = this;
      var cfg = this.curCfg || {};
      var key = (cfg.sKey || '').replace(/^\s+|\s+$/g, '');
      if (!key) {
        this.failSrc(seq, '请先在设置里填写搜索关键词');
        return;
      }
      var site = cfg.sSite || 'bing';
      var q = encodeURIComponent(key);
      var url = '';
      if (site === 'so360') {
        url = SEARCH_EP.so360 + q + '&pn=0&rn=30&_t=' + Date.now();
      } else if (site === 'booru') {
        url = SEARCH_EP.booru + q + '&limit=20&pid=0&json=1&_t=' + Date.now();
      } else {
        url = SEARCH_EP.bing + q + '&first=0&count=35&mmasync=1&_t=' + Date.now();
      }
      console.warn('[RP] search ' + site + ' ' + url);

      this.httpGet(url).then(function (txt) {
        if (seq !== self.reqSeq) return;
        var list = self.parseSearch(site, txt);
        console.warn('[RP] search parsed ' + list.length);
        if (!list.length) {
          self.failSrc(seq, '没有搜到可显示的图片');
          return;
        }
        self.searchResults = list;
        self.searchSel = {};
        if ((cfg.sView || 'grid') === 'grid') {
          // 多图选择：弹出结果墙，用户点选查看
          self.searchShow = true;
          self.onImgError('');   // 释放 busy，等用户点选
          self.imgHint = '搜到 ' + list.length + ' 张，点选查看';
          self.busy = false;
        } else {
          // 单张轮换：直接显示第一张
          self.showSearchItem(0);
        }
      })['catch'](function (e) {
        self.failSrc(seq, '搜索失败：' + e);
      });
    },

    parseSearch: function (site, txt) {
      var out = [];
      var s = '' + (txt || '');
      var i, m;

      if (site === 'so360') {
        var obj = null;
        try { obj = JSON.parse(s); } catch (e) {}
        if (obj) {
          var arr = (obj.data && obj.data.list) || obj.list || [];
          for (i = 0; i < arr.length && out.length < 60; i++) {
            var o = arr[i];
            var f = o.imgurl || o.thumb || o.cover || '';
            if (!f) continue;
            if (f.indexOf('//') === 0) f = 'https:' + f;
            out.push({ thumb: o.thumb || f, full: f, label: o.title || '' });
          }
        }
        return out;
      }

      if (site === 'booru') {
        var ob = null;
        try { ob = JSON.parse(s); } catch (e) {}
        var posts = [];
        if (ob && ob.length !== undefined) posts = ob;
        else if (ob && ob.posts) posts = ob.posts;
        for (i = 0; i < posts.length && out.length < 60; i++) {
          var p = posts[i];
          var full = p.file_url || p.sample_url || p.preview_url || '';
          if (!full) continue;
          out.push({
            thumb: p.preview_url || p.sample_url || full,
            full: full,
            label: (p.tags || '').slice(0, 40)
          });
        }
        return out;
      }

      // Bing：async 接口返回 HTML，每个结果是一个 <a class="iusc" m="{...}">，
      // m 里是 HTML 转义过的 JSON（含 murl 原图 / turl 缩略图 / t 标题）。
      // 逐项解析最可靠：单用正则抓 murl 会漏掉配对的 turl，也抓不到标题。
      var reItem = /\sm="(\{[^"]*?\})"/g;
      while ((m = reItem.exec(s)) !== null && out.length < 60) {
        var raw = m[1]
          .replace(/&quot;/g, '"')
          .replace(/&amp;/g, '&')
          .replace(/&lt;/g, '<')
          .replace(/&gt;/g, '>')
          .replace(/&#39;/g, "'");
        var j = null;
        try { j = JSON.parse(raw); } catch (e) { continue; }
        var full0 = j.murl || '';
        if (!full0 || full0.indexOf('http') !== 0) continue;
        out.push({
          thumb: j.turl || full0,
          full: full0,
          label: (j.t || '').slice(0, 40)
        });
      }

      if (!out.length) {
        // 退路一：只抓 murl（顺序与 turl 一致，可按下标配对）
        var murls = [], turls = [];
        var reM = /murl&quot;:&quot;(.*?)&quot;/g;
        while ((m = reM.exec(s)) !== null && murls.length < 60) {
          murls.push(m[1].replace(/\\\//g, '/').replace(/&amp;/g, '&'));
        }
        var reT = /turl&quot;:&quot;(.*?)&quot;/g;
        while ((m = reT.exec(s)) !== null && turls.length < 60) {
          turls.push(m[1].replace(/\\\//g, '/').replace(/&amp;/g, '&'));
        }
        var useThumb = turls.length === murls.length;
        for (i = 0; i < murls.length; i++) {
          if (murls[i].indexOf('http') !== 0) continue;
          // 有些 murl 是 bing 自己的 OGC 包装地址（动图），里面才是真实源
          if (murls[i].indexOf('bing.com/th/id/OGC') > 0) continue;
          out.push({
            thumb: useThumb && turls[i] ? turls[i] : murls[i],
            full: murls[i],
            label: ''
          });
        }
      }

      if (!out.length) {
        // 退路二：直接扫图片扩展名链接
        var re2 = /https?:\/\/[^\s"'<>\\)]+?\.(?:jpg|jpeg|png|webp)/gi;
        var seen = {};
        while ((m = re2.exec(s)) !== null && out.length < 60) {
          var uu = m[0];
          if (seen[uu]) continue;
          seen[uu] = 1;
          out.push({ thumb: uu, full: uu, label: '' });
        }
      }
      return out;
    },

    // 点选搜索结果里的第 i 张
    showSearchItem: function (i) {
      var it = this.searchResults[i];
      if (!it) return;
      this.searchShow = false;
      this.imgMeta = it.label || ('搜索第 ' + (i + 1) + ' 张');
      this.bigUrl = it.full;
      this.bigShown = false;
      this.setImg(it.thumb || it.full, '搜索');
      console.warn('[RP] search show #' + i + ' ' + (it.full || '').slice(0, 80));
    },

    toggleSearchSel: function (i) {
      var sel = this.searchSel;
      if (sel[i]) delete sel[i];
      else sel[i] = true;
      // Vue2 需要显式赋值才能触发更新
      this.searchSel = Object.assign({}, sel);
    },

    // 切换多选模式（关闭多选时清空已选，避免误删）
    searchPickMode: function () {
      this.searchPick = !this.searchPick;
      if (!this.searchPick) this.searchSel = {};
      console.warn('[RP] search pick=' + this.searchPick);
    },

    clearSearchSel: function () {
      this.searchSel = {};
      this.searchSaveText = '';
    },

    searchSelCount: function () {
      var n = 0;
      for (var k in this.searchSel) { if (this.searchSel[k]) n++; }
      return n;
    },

    closeSearch: function () {
      this.searchShow = false;
      if (!this.imgUrl) {
        this.imgHint = '点「获取图片」重新搜索';
        this.busy = false;
        this.loading = false;
      }
    },

    // 批量保存勾选的搜索结果
    saveSearchSelected: function () {
      var self = this;
      if (this.searchSaveBusy) return;
      var picks = [];
      for (var k in this.searchSel) {
        if (this.searchSel[k] && this.searchResults[k]) picks.push(this.searchResults[k]);
      }
      if (!picks.length) {
        this.searchSaveText = '先勾选要保存的图片';
        return;
      }
      this.searchSaveBusy = true;
      this.searchSaveText = '正在保存 0/' + picks.length;
      var i = 0;
      var step = function () {
        if (i >= picks.length) {
          self.searchSaveBusy = false;
          self.searchSaveText = '已保存 ' + picks.length + ' 张';
          if (self.galleryShow) { try { self.scanGallery(); } catch (e) {} }
          return;
        }
        var it = picks[i];
        self.searchSaveText = '正在保存 ' + (i + 1) + '/' + picks.length;
        i++;
        try {
          self.saveFrom(it.full || it.thumb, function () { setTimeout(step, 260); });
        } catch (e) { setTimeout(step, 260); }
      };
      step();
    },

    // ============ 动图 ============
    fetchGif: function (src, seq) {
      var self = this;
      var cfg = this.curCfg || {};
      var gs = cfg.gSrc || 'otaku';
      var url = '';
      var key = (cfg.gKey || '').replace(/^\s+|\s+$/g, '');

      if (gs === 'cat') {
        url = 'https://api.thecatapi.com/v1/images/search?limit=1&mime_types=gif&_t=' + Date.now();
      } else if (gs === 'bing') {
        var q = encodeURIComponent((key || '猫') + ' gif');
        url = SEARCH_EP.bing + q + '&first=0&count=35&mmasync=1&_t=' + Date.now();
      } else {
        // otakugifs 的 reaction 名是固定集合；nekos.life 作为退路
        var t = cfg.gType || 'hug';
        url = 'https://api.otakugifs.xyz/gif?reaction=' + t + '&_t=' + Date.now();
      }
      console.warn('[RP] gif ' + gs + ' ' + url);

      this.httpGet(url).then(function (txt) {
        if (seq !== self.reqSeq) return;
        var u = self.parseGif(gs, txt);
        if (!u) { self.failSrc(seq, '这次没返回可显示的动图，再点一次换一张'); return; }
        self.imgMeta = 'GIF · ' + gs;
        self.setImg(u, '动图');
      })['catch'](function (e) {
        self.failSrc(seq, '动图请求失败：' + e);
      });
    },

    parseGif: function (gs, txt) {
      var s = '' + (txt || '');
      if (gs === 'bing') {
        var list = this.parseSearch('bing', s);
        // Bing 的 murl 多是静态图，优先挑 .gif
        for (var i = 0; i < list.length; i++) {
          if (/\.gif(\?|$)/i.test(list[i].full)) return list[i].full;
        }
        return list.length ? list[0].full : '';
      }
      var obj = null;
      try { obj = JSON.parse(s); } catch (e) { return ''; }
      if (!obj) return '';
      if (obj.length !== undefined) {
        // thecatapi: [{url:...}]
        return (obj[0] && (obj[0].url || '')) || '';
      }
      return obj.gif || obj.url || '';
    },

    // ============ 自定义接口 ============
    // 先当图片直链试；不是图片就按网页解析（og:image / img[src] / data-src / srcset）。
    fetchCustom: function (src, seq) {
      var self = this;
      var cfg = this.curCfg || {};
      var u = (cfg.cUrl || '').replace(/^\s+|\s+$/g, '');
      if (!u || u.indexOf('http') !== 0) {
        this.failSrc(seq, '请先填写有效的 http/https 接口 URL');
        return;
      }
      if (cfg.cBust === '1') {
        u += (u.indexOf('?') >= 0 ? '&' : '?') + '_t=' + Date.now();
      }

      // 明确是图片后缀：直接喂给 image 组件，不必下正文
      if (/\.(?:jpg|jpeg|png|gif|webp|bmp|avif)(?:\?|$)/i.test(u)) {
        console.warn('[RP] custom direct img');
        this.imgMeta = '自定义';
        this.setImg(u, '自定义');
        return;
      }

      console.warn('[RP] custom page ' + u);
      this.httpGet(u).then(function (txt) {
        if (seq !== self.reqSeq) return;
        var cands = self.parsePageImgs(txt, u);
        console.warn('[RP] custom cands ' + cands.length);
        if (!cands.length) {
          self.failSrc(seq, '网页/接口里没找到可显示的图片');
          return;
        }
        self.customCands = cands;
        self.customPos = 0;
        self.imgMeta = '自定义 · 网页找到 ' + cands.length + ' 张';
        self.setImg(cands[0], '自定义');
      })['catch'](function (e) {
        // 下正文失败也可能本身就是张图
        console.warn('[RP] custom page fail ' + e);
        self.imgMeta = '自定义';
        self.setImg(u, '自定义');
      });
    },

    // 从网页 HTML 里找图片：优先 og:image，其次 img 的各类懒加载属性
    parsePageImgs: function (html, base) {
      var s = '' + (html || '');
      var out = [];
      var seen = {};
      var push = function (raw) {
        if (!raw) return;
        var u = ('' + raw).replace(/&amp;/g, '&').replace(/^\s+|\s+$/g, '');
        if (!u || u.indexOf('data:') === 0 || u.indexOf('javascript:') === 0) return;
        if (u.indexOf('//') === 0) u = 'https:' + u;
        else if (u.indexOf('/') === 0) {
          var m = /^(https?:\/\/[^\/]+)/.exec(base || '');
          if (m) u = m[1] + u;
        }
        if (u.indexOf('http') !== 0) return;
        if (seen[u]) return;
        seen[u] = 1;
        out.push(u);
      };

      // og:image / twitter:image
      var m;
      var reOg = /<meta[^>]+(?:property|name)=["'](?:og:image(?::url|:secure_url)?|twitter:image(?::src)?|image)["'][^>]*content=["']([^"']+)["']/gi;
      while ((m = reOg.exec(s)) !== null) push(m[1]);
      var reOg2 = /<meta[^>]+content=["']([^"']+)["'][^>]*(?:property|name)=["'](?:og:image|twitter:image)["']/gi;
      while ((m = reOg2.exec(s)) !== null) push(m[1]);

      // link rel=image_src
      var reLink = /<link[^>]+rel=["']image_src["'][^>]*href=["']([^"']+)["']/gi;
      while ((m = reLink.exec(s)) !== null) push(m[1]);

      // img: src / data-src / data-original / data-lazy-src / srcset
      var attrs = ['data-original', 'data-src', 'data-lazy-src', 'data-actualsrc', 'src', 'srcset'];
      for (var ai = 0; ai < attrs.length; ai++) {
        var re = new RegExp('<img[^>]+' + attrs[ai] + '=["\']([^"\']+)["\']', 'gi');
        while ((m = re.exec(s)) !== null) {
          var v = m[1];
          if (attrs[ai] === 'srcset') {
            var first = v.split(',')[0].replace(/^\s+|\s+$/g, '').split(' ')[0];
            push(first);
          } else push(v);
        }
      }

      // CSS background-image
      var reCss = /background(?:-image)?\s*:\s*url\(["']?([^"')]+)["']?\)/gi;
      while ((m = reCss.exec(s)) !== null) push(m[1]);

      // 最后兜底：裸的图片链接
      var reBare = /https?:\/\/[^\s"'<>\\)]+?\.(?:jpg|jpeg|png|webp|gif)(?:\?[^\s"'<>\\)]*)?/gi;
      while ((m = reBare.exec(s)) !== null) push(m[0]);

      return out.slice(0, 20);
    },

    // 自定义源：网页有多张候选时，手动换下一张
    customNext: function () {
      if (!this.customCands.length) { this.fetchImage(); return; }
      this.customPos = (this.customPos + 1) % this.customCands.length;
      var u = this.customCands[this.customPos];
      this.imgMeta = '自定义 · 第 ' + (this.customPos + 1) + '/' + this.customCands.length + ' 张';
      this.setImg(u, '自定义');
    },

    parseJson: function (id, txt) {
      var obj = null;
      try { obj = JSON.parse(txt); } catch (e) {
        console.warn('[RP] not-json ' + e);
        return null;
      }

      if (id === 'yuki') {
        // 实际返回：{"success":true,"data":{"id","title","urls":{mini,thumb,small,regular,original},
        //            "tags":[...],"user":{"id","name","account"},"isAvailable":true}}
        var d0 = obj.data || obj;
        if (d0.isAvailable === false) return null;
        var urls0 = d0.urls || {};
        var want = (this.curCfg && this.curCfg.size) || 'regular';
        var u = urls0[want] || urls0.regular || urls0.original || urls0.small || '';
        if (!u) u = d0.url || d0.original_url || '';
        if (!u) return null;
        var meta0 = [];
        if (d0.title) meta0.push(d0.title);
        if (d0.user && d0.user.name) meta0.push(d0.user.name);
        else if (d0.author) meta0.push(d0.author);
        if (d0.id) meta0.push('PID:' + d0.id);
        if (d0.tags && d0.tags.length) meta0.push(d0.tags.slice(0, 3).join(','));
        return { url: this.proxyUrl(u), meta: meta0.join(' · ') };
      }

      if (id === 'lolicon') {
        var arr = obj.data || [];
        if (!arr.length) return null;
        var o = arr[0];
        var uu = '';
        // lolicon 的 urls 只含当前 size 对应的一个键：
        // small / mini / thumb / regular / original，不能只认 regular。
        if (o.urls) {
          var uk = ['small', 'mini', 'thumb', 'regular', 'original'];
          for (var ui = 0; ui < uk.length; ui++) {
            if (o.urls[uk[ui]]) { uu = o.urls[uk[ui]]; break; }
          }
          if (!uu) {
            for (var kk in o.urls) { if (o.urls[kk]) { uu = o.urls[kk]; break; } }
          }
        }
        if (!uu) return null;
        var m2 = [];
        if (o.title) m2.push(o.title);
        if (o.author) m2.push(o.author);
        if (o.pid) m2.push('PID:' + o.pid);
        if (o.tags && o.tags.length) m2.push(o.tags.slice(0, 3).join(','));
        return { url: this.proxyUrl(uu), meta: m2.join(' · ') };
      }

      return null;
    },

    setImg: function (url, label) {
      this.imgUrl = url;
      this.remoteUrl = url;
      // 换图必换 key，强制销毁旧 image 组件，否则设备端不重新下载。
      this.imgKey++;
      this.imgHint = label + ' · ' + (Date.now() - this.t0) + 'ms';
      this.loading = false;
      this.busy = false;
      this.stopWait();
      this.recordDur(false);
      console.warn('[RP] img key=' + this.imgKey + ' ' + url.slice(0, 90));
    },

    proxyUrl: function (u) {
      if (!u) return '';
      var proxy = (this.curCfg && this.curCfg.proxy) || 'i.pixiv.re';
      // 已经是代理域名：直接用
      if (u.indexOf('i.pixiv.re') >= 0) return u;
      // yuki 同站代理（pixiv.yuki.sh/image/...）本身就是可访问的图床，
      // 不能再被改写成 i.pixiv.re，否则路径结构不对会 404。
      if (u.indexOf('pixiv.yuki.sh') >= 0) return u;
      // 非 pixiv 域名：直连
      if (u.indexOf('pximg') < 0 && u.indexOf('pixiv') < 0) return u;
      // pximg.net 等：换成代理域名
      var m = /^https?:\/\/[^\/]+\/(.*)$/.exec(u);
      if (m && proxy) return 'https://' + proxy + '/' + m[1];
      return u;
    },

    // ============ 图片事件 ============
    onImgLoad: function () {
      console.warn('[RP] img loaded key=' + this.imgKey);
      if (this.loadTimer) { clearTimeout(this.loadTimer); this.loadTimer = null; }
      this.loading = false;
      this.busy = false;
      this.stopWait();
      if (!this.upgrading) this.recordDur(false);
    },

    onImgError: function (msg) {
      console.warn('[RP] img error ' + (msg || '') + ' key=' + this.imgKey);
      if (this.loadTimer) { clearTimeout(this.loadTimer); this.loadTimer = null; }
      this.loading = false;
      this.busy = false;
      this.stopWait();
      this.imgHint = '取图失败' + (msg ? '：' + msg : '');
      this.imgUrl = '';
      this.imgKey++;
    },

    waitForPaint: function (cb) {
      var done = false;
      var fire = function () { if (!done) { done = true; cb(); } };
      try { setTimeout(fire, 120); } catch (e) { fire(); }
    },

    // ============ 大图升级 ============
    upgradeToBig: function () {
      if (!this.bigUrl || this.bigShown || this.upgrading) return;
      var self = this;
      this.upgrading = true;
      this.pendingBig = this.bigUrl;
      console.warn('[RP] upgrade big');
      this.waitForPaint(function () {
        self.imgUrl = self.bigUrl;
        self.imgKey++;
        self.bigShown = true;
        self.upgrading = false;
        if (self.saveAfterBig) {
          self.saveAfterBig = false;
          self.download();
        }
      });
    },

    // ============ HTTP ============
    httpGet: function (url) {
      return new Promise(function (resolve, reject) {
        var api = $falcon.jsapi;
        if (!api) { reject('no-http-request'); return; }

        var fn = null, owner = null;
        if (api.http && typeof api.http.request === 'function') {
          fn = api.http.request; owner = api.http;
        } else if (typeof api['http.request'] === 'function') {
          fn = api['http.request']; owner = api;
        }
        if (!fn) { reject('no-http-request'); return; }

        var p;
        try {
          p = fn.call(owner, { url: url, method: 'GET', timeout: 20000 });
        } catch (e1) { reject('throw ' + e1); return; }

        var settle = function (r) { resolve(unwrapHttp(r)); };
        var fail = function (e2) { reject('throw ' + e2); };

        if (p && typeof p.then === 'function') {
          p.then(settle)['catch'](fail);
        } else {
          settle(p);
        }
      });
    },

    storageGet: function (k, cb) {
      try {
        var api = $falcon.jsapi;
        var fn = (api.storage && api.storage.getStorage) || api['storage.getStorage'];
        if (!fn) { cb && cb(null); return; }
        var p = fn.call(api.storage || api, { key: k });
        if (p && typeof p.then === 'function') {
          p.then(function (r) {
            var v = r;
            if (v && typeof v === 'object' && v.data !== undefined) v = v.data;
            cb && cb(v);
          })['catch'](function () { cb && cb(null); });
        } else {
          cb && cb(p);
        }
      } catch (e) { cb && cb(null); }
    },

    storageSet: function (k, v) {
      try {
        var api = $falcon.jsapi;
        var fn = (api.storage && api.storage.setStorage) || api['storage.setStorage'];
        if (!fn) return;
        fn.call(api.storage || api, { key: k, data: v });
      } catch (e) {}
    },

    // ============ 保存 ============
    // 保存目录已固定为自定义相册目录，此入口改为打开相册
    toggleSaveDir: function () {
      this.openGallery();
    },

    // ============ 相册 ============
    // 参考 loli：本地图用 file:// 喂给 image 组件，列目录靠 Shell 跑 find/ls，
    // 读不到时再退回 base64 data URI（loli 也这么做，有 4MB 上限）。
    fileSize: function (path) {
      var out = this.shell('wc -c < "' + path + '" 2>/dev/null || echo 0');
      var n = parseInt(('' + (out || '')).replace(/[^0-9]/g, '').slice(0, 12), 10);
      return isNaN(n) ? 0 : n;
    },

    gallerySizeText: function (n) {
      if (!n || n <= 0) return '?';
      if (n >= 1024 * 1024) return (n / 1024 / 1024).toFixed(1) + 'MB';
      return Math.round(n / 1024) + 'KB';
    },

    openGallery: function () {
      this.galleryShow = true;
      this.galleryDelAsk = false;
      this.scanGallery();
    },

    closeGallery: function () {
      this.galleryShow = false;
      this.galleryDelAsk = false;
      this.gallerySrc = '';
      this.galleryMsg = '';
      console.warn('[RP] gallery close');
    },

    scanGallery: function () {
      var self = this;
      if (this.galleryBusy) return;
      this.galleryBusy = true;
      this.galleryMsg = '正在扫描…';
      // 两个目录：自定义相册目录优先，其次系统相册目录（以前保存的图）
      var globs =
        '"' + ALBUM_DIR + '"/*.jpg "' + ALBUM_DIR + '"/*.jpeg "' + ALBUM_DIR + '"/*.JPG ' +
        '"' + ALBUM_DIR + '"/*.png "' + ALBUM_DIR + '"/*.webp ' +
        '"' + SYS_PIC_DIR + '"/*.jpg "' + SYS_PIC_DIR + '"/*.JPG ' +
        '"' + SYS_PIC_DIR + '"/*.jpeg "' + SYS_PIC_DIR + '"/*.png ' +
        '"' + SYS_PIC_DIR + '"/*.webp';
      var cmd = 'mkdir -p "' + ALBUM_DIR + '" 2>/dev/null; ' +
        'for f in ' + globs + '; do ' +
        '[ -f "$f" ] || continue; ' +
        's=$(wc -c < "$f" 2>/dev/null || echo 0); ' +
        'printf "%s\\t%s\\n" "$f" "$s"; ' +
        'done | head -n 400';
      console.warn('[RP] gallery scan');
      var out = this.shell(cmd);
      var album = [], sys = [];
      var lines = ('' + (out || '')).split('\n');
      for (var i = 0; i < lines.length; i++) {
        var ln = lines[i].replace(/\r/g, '');
        var p = ln.indexOf('\t');
        if (p < 0) continue;
        var path = ln.slice(0, p).replace(/^\s+|\s+$/g, '');
        var size = parseInt(ln.slice(p + 1).replace(/[^0-9]/g, '').slice(0, 12), 10);
        if (path.indexOf('/') !== 0) continue;
        if (isNaN(size)) size = 0;
        var name = path.split('/').pop();
        var item = { name: name, path: path, size: size };
        if (path.indexOf(ALBUM_DIR + '/') === 0) album.push(item);
        else sys.push(item);
      }
      var byNameDesc = function (a, b) { return a.name < b.name ? 1 : (a.name > b.name ? -1 : 0); };
      album.sort(byNameDesc);
      sys.sort(byNameDesc);
      var list = album.concat(sys).slice(0, 120);
      this.galleryBusy = false;
      this.galleryList = list;
      this.galleryMsg = list.length ? '' : '相册为空，先保存一张图片吧';
      console.warn('[RP] gallery count=' + list.length + ' album=' + album.length + ' sys=' + sys.length);
      if (list.length) this.showGalleryIdx(0);
      else { this.gallerySrc = ''; this.galleryKey++; }
    },

    showGalleryIdx: function (i) {
      if (!this.galleryList.length) { this.gallerySrc = ''; return; }
      if (i < 0) i = this.galleryList.length - 1;
      if (i >= this.galleryList.length) i = 0;
      this.galleryIdx = i;
      this.galleryB64 = '';
      this.galleryZoom = 1;   // 换图回到 1:1
      this.galleryX = 0;
      this.galleryY = 0;
      this.galleryDrag = null;
      this.galleryLoadState = 'pending';
      this.galleryMsg = '';
      // loli 约定：本地路径用 file:// 前缀（原子 7605：只支持 http(s)、file://、base64://）
      this.galleryStage = 0;
      this.gallerySrc = 'file://' + this.galleryList[i].path;
      this.galleryKey++;
      console.warn('[RP] gallery show #' + i + ' stage=0 ' + this.galleryList[i].path);
    },

    // 设备 image 组件的 load/error 事件历史上并不总是触发（远程图曾出现既不 load 也不 error）。
    // 所以不做定时自动换源 —— 那会把「可能已经正常显示」的 file:// 图换掉。
    // 只在收到明确 error 时自动降级一级；用户看不到图时点「换方式」手动轮换。
    onGalleryLoad: function () {
      console.warn('[RP] gallery loaded stage=' + this.galleryStage);
      this.galleryLoadState = 'ok';
    },

    onGalleryError: function () {
      console.warn('[RP] gallery error stage=' + this.galleryStage);
      if (this.galleryStage >= 2) { this.galleryMsg = '预览失败'; return; }
      this.galleryFallback();
    },

    gallerySchemeName: function () {
      return ['file', 'data', 'base64'][this.galleryStage] || 'file';
    },

    // 读本地图转 base64（loli 原子 3931 / 3628：base64 -w 0，4MB 上限）
    readGalleryB64: function (it) {
      if (this.galleryB64) return this.galleryB64;
      var sz = this.fileSize(it.path);
      if (sz <= 0 || sz > 4 * 1024 * 1024) {
        console.warn('[RP] gallery b64 skip size=' + sz);
        return '';
      }
      var out = this.shell('base64 -w 0 "' + it.path + '" 2>/dev/null || ' +
                           'base64 "' + it.path + '" 2>/dev/null | tr -d "\\n"');
      var b64 = ('' + (out || '')).replace(/[\r\n\t ]/g, '');
      console.warn('[RP] gallery b64 len=' + b64.length);
      this.galleryB64 = b64;
      return b64;
    },

    // 把当前图的显示方式设为指定级：0=file:// 1=data: 2=base64://
    // 真机实测（12-12 用户反馈）：三种 image 组件都吃，稳定性 file > data ≈ base64 → file 首位，其余按兜底排。
    applyGalleryStage: function (stage) {
      var it = this.galleryList[this.galleryIdx];
      if (!it) return;
      this.galleryStage = stage;
      this.galleryLoadState = 'pending';
      this.galleryMsg = '';
      if (stage === 0) {
        this.gallerySrc = 'file://' + it.path;
      } else {
        var b64 = this.readGalleryB64(it);
        if (b64.length < 64) {
          this.galleryMsg = '预览失败（读不到图片数据）';
          console.warn('[RP] gallery b64 empty len=' + b64.length);
          return;
        }
        var ext = it.path.split('.').pop().toLowerCase();
        var mime = (ext === 'png') ? 'image/png' : (ext === 'webp' ? 'image/webp' : 'image/jpeg');
        if (stage === 1) this.gallerySrc = 'data:' + mime + ';base64,' + b64;
        else this.gallerySrc = 'base64://' + b64;
      }
      this.galleryKey++;
      console.warn('[RP] gallery stage=' + this.galleryStage + ' src=' + this.gallerySrc.slice(0, 24));
    },

    // error 事件触发的自动降级（只降一级；到最终级停住）
    galleryFallback: function () {
      if (this.galleryStage >= 2) { this.galleryMsg = '预览失败'; return; }
      this.applyGalleryStage(this.galleryStage + 1);
    },

    // 用户手动轮换：file:// -> data: -> base64:// -> file://
    galleryCycleScheme: function () {
      var next = this.galleryStage + 1;
      if (next > 2) next = 0;
      this.applyGalleryStage(next);
    },

    // ============ 相册图片放大（1-8x）============
    // scale/translate 作用在包裹 image 的容器 div 上（与全屏 fsCanvas 同款 transform），
    // 不依赖 image 组件自身是否响应 src/style 变化。
    galleryClampZoom: function () {
      if (this.galleryZoom < 1) this.galleryZoom = 1;
      if (this.galleryZoom > 8) this.galleryZoom = 8;
      this.galleryZoom = Math.round(this.galleryZoom * 10) / 10;
    },
    galleryZoomIn: function () {
      this.galleryZoom = Math.min(8, this.galleryZoom + 0.5);
      this.galleryClampZoom();
      console.warn('[RP] gallery zoom+ =' + this.galleryZoom);
    },
    galleryZoomOut: function () {
      this.galleryZoom = Math.max(1, this.galleryZoom - 0.5);
      this.galleryClampZoom();
      console.warn('[RP] gallery zoom- =' + this.galleryZoom);
    },
    galleryZoomReset: function () {
      this.galleryZoom = 1;
      this.galleryX = 0;
      this.galleryY = 0;
      this.galleryDrag = null;
      this.galleryClampZoom();
      console.warn('[RP] gallery zoom reset');
    },

    onGalleryTouchStart: function (e) {
      var ts = e.changedTouches || e.touches || [];
      if (ts.length >= 2) {
        var dx = ts[0].pageX - ts[1].pageX;
        var dy = ts[0].pageY - ts[1].pageY;
        this.galleryDrag = { dist: Math.sqrt(dx * dx + dy * dy), scale: this.galleryZoom };
      } else if (ts.length === 1) {
        this.galleryDrag = { x: ts[0].pageX, y: ts[0].pageY,
                             sx: this.galleryX, sy: this.galleryY };
      }
    },

    onGalleryTouchMove: function (e) {
      if (!this.galleryDrag) return;
      var ts = e.changedTouches || e.touches || [];
      if (ts.length >= 2 && this.galleryDrag.dist) {
        var dx = ts[0].pageX - ts[1].pageX;
        var dy = ts[0].pageY - ts[1].pageY;
        var d = Math.sqrt(dx * dx + dy * dy);
        this.galleryZoom = this.galleryDrag.scale * (d / this.galleryDrag.dist);
        this.galleryClampZoom();
      } else if (ts.length === 1 && this.galleryDrag.sx !== undefined) {
        this.galleryX = this.galleryDrag.sx + (ts[0].pageX - this.galleryDrag.x);
        this.galleryY = this.galleryDrag.sy + (ts[0].pageY - this.galleryDrag.y);
      }
    },

    onGalleryTouchEnd: function () {
      this.galleryDrag = null;
    },

    galleryStep: function (d) {
      if (!this.galleryList.length) return;
      this.showGalleryIdx(this.galleryIdx + d);
    },

    galleryPick: function (i) {
      if (i === this.galleryIdx) return;
      this.showGalleryIdx(i);
    },

    galleryDelete: function () {
      if (!this.galleryList.length) return;
      this.galleryDelAsk = true;
    },

    galleryDelCancel: function () {
      this.galleryDelAsk = false;
    },

    galleryDelConfirm: function () {
      var it = this.galleryList[this.galleryIdx];
      this.galleryDelAsk = false;
      if (!it) return;
      var out = this.shell('rm -f "' + it.path + '" 2>&1; echo RC=$?');
      console.warn('[RP] gallery del ' + it.path + ' out=' + out);
      // 重新扫描；若删空则停在空相册
      this.scanGallery();
    },

    download: function () {
      this.saveAsk = true;
      console.warn('[RP] saveAsk');
    },

    saveAskNow: function () {
      this.saveAsk = false;
      this.saveFrom(this.imgUrl);
    },

    saveAskWait: function () {
      this.saveAsk = false;
      this.saveAfterBig = true;
      if (this.bigUrl && !this.bigShown) this.upgradeToBig();
      else this.saveFrom(this.imgUrl);
    },

    saveAskCancel: function () {
      this.saveAsk = false;
      console.warn('[RP] save cancel');
    },

    // 用 bridge 的 Shell 执行命令
    shell: function (cmd) {
      try {
        if (typeof bridge === 'undefined' || !bridge || !bridge.Shell) return null;
        var r = bridge.Shell.exec(cmd);
        if (r && typeof r === 'object') return '' + (r.output || '');
        return '' + (r || '');
      } catch (e) {
        console.warn('[RP] shell err: ' + e);
        return null;
      }
    },

    saveFrom: function (url, cb) {
      var self = this;
      if (!url) { console.warn('[RP] no-path'); if (cb) cb(false); return; }

      var api = $falcon.jsapi;
      var t0 = Date.now();
      var name = 'rp_' + t0 + '.jpg';
      // 用 UI 里显示并被用户切换的目录（已修正为设备真实存在的目录）
      var dir = this.saveDir;
      if (!dir || typeof dir !== 'string' || dir.indexOf('/userdisk/') !== 0) {
        dir = ALBUM_DIR;
        this.saveDir = dir;
        this.saveDirName = ALBUM_DIR.split('/').pop();
      }
      var dst = dir + '/' + name;

      this.imgHint = '下载中…';
      console.warn('[RP] dl ' + url.slice(0, 70) + ' -> ' + dst);

      // ---- 落盘复制 + 严格校验 ----
      // 旧版 bug：ls 报错行里也含文件名，光 indexOf(name) 会误判成功。
      // 现在要求 cp 的 RC=0 且目标文件确实存在、为普通文件且字节数 > 0。
      var sizeOf = function (path) {
        var chk = self.shell('test -f "' + path + '" && wc -c < "' + path + '" || echo NOFILE');
        var n = parseInt(('' + (chk || '')).replace(/[^0-9]/g, '').slice(0, 12), 10);
        return isNaN(n) ? 0 : n;
      };
      var report = function (how, size) {
        self.lastSavePath = dst;
        self.imgHint = '已保存 ' + (Date.now() - t0) + 'ms';
        console.warn('[RP] SAVED ' + dst + ' size=' + size + ' via=' + how);
        self.saveAsk = false;
        // 相册开着的话，保存成功后立即重新扫描，让新图出现在相册里
        if (self.galleryShow) { try { self.scanGallery(); } catch (e) {} }
        if (cb) cb(true);
      };
      var mkDir = function () { self.shell('mkdir -p "' + dir + '" 2>/dev/null; echo DIR=$?'); };
      var finalize = function (src, how) {
        // 清理可能的历史残留（旧逻辑曾把 dst 当目录创建过），保证 dst 是普通文件
        self.shell('rm -rf "' + dst + '" 2>/dev/null');
        var out = self.shell('cp "' + src + '" "' + dst + '" 2>&1; echo RC=$?');
        console.warn('[RP] cp(' + how + ') out=' + out);
        var size = sizeOf(dst);
        if (size > 0) report(how, size);
        else {
          self.imgHint = '保存失败（cp 未落地）';
          console.warn('[RP] save fail: size=0 cp=' + out);
          self.saveAsk = false;
          if (cb) cb(false);
        }
      };

      var fallbackCurl = function (reason) {
        console.warn('[RP] fallback curl: ' + reason);
        // downloadFile 拿不到缓存路径时，直接用设备 curl 下载到目标目录
        var tmp = '/tmp/' + name;
        var c = self.shell('curl -k -sS -L --max-time 60 -o "' + tmp + '" "' + url + '" 2>&1; echo RC=$?');
        var ts = sizeOf(tmp);
        if (ts > 0) {
          mkDir();
          finalize(tmp, 'curl');
        } else {
          self.imgHint = '保存失败（下载失败）';
          console.warn('[RP] curl fail: ' + c + ' / ts=' + ts);
          self.saveAsk = false;
          if (cb) cb(false);
        }
      };

      var handle = function (v) {
        console.warn('[RP] dl ret ' + describeDownload(v));
        var p = cachePathOf(v);
        console.warn('[RP] cache=' + p);
        // 实测：downloadFile 把 savePath 当「目录」，result 是落盘的真实文件路径
        // （形如 <savePath>/<hash>）。只要它是个非空文件就 cp 到 dst。
        // 这样无论它落到临时目录、LRU 缓存、还是直接写文件，逻辑都成立。
        if (isGoodCache(p) && sizeOf(p) > 0) {
          mkDir();
          finalize(p, 'downloadFile');
          return;
        }
        // 万一它直接把完整文件写到了 dst
        if (sizeOf(dst) > 0) { report('direct', sizeOf(dst)); return; }
        fallbackCurl('downloadFile bad result: ' + describeDownload(v));
      };

      var fn = null, owner = null;
      if (api.http && typeof api.http.downloadFile === 'function') {
        fn = api.http.downloadFile; owner = api.http;
      } else if (typeof api['http.downloadFile'] === 'function') {
        fn = api['http.downloadFile']; owner = api;
      }
      if (!fn) { fallbackCurl('no downloadFile'); return; }

      // downloadFile 实测需要 savePath（不传则 error:3 "savePath is empty!"），
      // 且 savePath 是「目录」而非文件路径：返回 result = <savePath>/<hash>。
      // 用独立临时目录，避免把 dst 变成目录；handle 里再把真实文件 cp 到 dst。
      var dlDir = '/tmp/rp_dl_' + t0;
      self.shell('mkdir -p "' + dlDir + '" 2>/dev/null; echo DLDIR=$?');
      mkDir();
      try {
        var r = fn.call(owner, { url: url, savePath: dlDir });
        if (r && typeof r.then === 'function') {
          r.then(function (v) { handle(v); })['catch'](function (e) {
            console.warn('[RP] dl fail ' + e);
            fallbackCurl('promise reject');
          });
        } else {
          handle(r);
        }
      } catch (e) {
        console.warn('[RP] dl throw ' + e);
        fallbackCurl('throw ' + e);
      }
    },

    // ============ 全屏 ============
    openFullscreen: function () {
      if (!this.imgUrl) return;
      this.fullscreen = true;
      this.fsScale = 1;
      this.fsX = 0;
      this.fsY = 0;
      this.fsDrag = null;
      this.fsSuppress = false;
      this.fsMoved = false;
      this.fsLastMove = 0;
      this.fsStartSet = false;
      this.fsOpenT = Date.now();
      this.updateFsText();
      console.warn('[RP] fullscreen open');
    },

    closeFullscreen: function () {
      this.fullscreen = false;
      this.stopFsAnim();
      if (this.fsSupTimer) { clearTimeout(this.fsSupTimer); this.fsSupTimer = null; }
      this.fsDrag = null;
      this.fsSuppress = false;
      this.fsMoved = false;
      this.fsLastMove = 0;
      this.fsStartSet = false;
      console.warn('[RP] fullscreen close');
    },

    onStageClick: function () {
      this.openFullscreen();
    },

    // 全屏舞台点击：**滑过之后设备补发的合成 click 一律吞掉**，否则一滑就退出预览。
    // 关闭由 onFsTouchEnd 的「真轻点」分支负责（见下方），这里只在完全拿不到 touch 事件时兜底。
    onFsStageClick: function () {
      if (!this.fullscreen) { console.warn('[RP] fs click ignored (already closed)'); return; }
      var now = Date.now();
      var late = this.fsLastMove && (now - this.fsLastMove < 900);
      if (this.fsSuppress || late) {
        this.fsSuppress = false;
        console.warn('[RP] fs click swallowed late=' + late);
        return;
      }
      if (this.fsSawTouch) {
        // 设备能派发 touch 事件 -> 关闭只认 touchend 的轻点，click 永远不关
        console.warn('[RP] fs click ignored (touch mode)');
        return;
      }
      // 完全没有 touch 事件的环境，退化回 click 关闭
      if (this.fsOpenT && (now - this.fsOpenT < 500)) {
        console.warn('[RP] fs click ignored (just opened)');
        return;
      }
      this.closeFullscreen();
    },

    stopFsAnim: function () {
      if (this.fsTimer) { clearTimeout(this.fsTimer); this.fsTimer = null; }
    },

    clampFs: function () {
      if (this.fsScale < 1) this.fsScale = 1;
      if (this.fsScale > 8) this.fsScale = 8;   // 放大上限 8x（原 5x）
      this.fsCanIn = this.fsScale < 8;
      this.fsCanOut = this.fsScale > 1;
      this.updateFsText();
    },

    updateFsText: function () {
      this.fsZoomText = Math.round(this.fsScale * 100) + '%';
      this.fsCanvasStyle = 'transform: translate(' + Math.round(this.fsX) + 'px, ' +
        Math.round(this.fsY) + 'px) scale(' + this.fsScale + '); transform-origin: center center;';
    },

    animateFs: function (toScale) {
      var self = this;
      this.stopFsAnim();
      var from = this.fsScale;
      var steps = 8;
      var i = 0;
      var tick = function () {
        i++;
        self.fsScale = from + (toScale - from) * (i / steps);
        self.clampFs();
        if (i < steps) self.fsTimer = setTimeout(tick, 16);
      };
      tick();
    },

    zoomIn: function () { this.animateFs(Math.min(8, this.fsScale + 0.5)); },
    zoomOut: function () { this.animateFs(Math.max(1, this.fsScale - 0.5)); },
    zoomReset: function () {
      this.fsScale = 1; this.fsX = 0; this.fsY = 0;
      this.clampFs();
    },

    onFsTouchStart: function (e) {
      var ts = e.changedTouches || e.touches || [];
      this.fsSawTouch = true;
      this.fsMoved = false;
      this.fsSuppress = false;
      this.fsLastMove = 0;          // 新手势开始，上一轮的迟到 click 判定作废
      this.fsStartX = ts.length ? ts[0].pageX : 0;
      this.fsStartY = ts.length ? ts[0].pageY : 0;
      this.fsStartSet = ts.length > 0;
      this.fsStartT = Date.now();
      if (ts.length >= 2) {
        var dx = ts[0].pageX - ts[1].pageX;
        var dy = ts[0].pageY - ts[1].pageY;
        this.fsDrag = { dist: Math.sqrt(dx * dx + dy * dy), scale: this.fsScale };
      } else if (ts.length === 1) {
        this.fsDrag = { x: ts[0].pageX, y: ts[0].pageY, sx: this.fsX, sy: this.fsY };
      }
    },

    onFsTouchMove: function (e) {
      if (!this.fsDrag) return;
      var ts = e.changedTouches || e.touches || [];
      // 位移超过阈值才算"滑动"，用于抑制随后的 click
      if (ts.length === 1 && !this.fsMoved) {
        var mdx = ts[0].pageX - this.fsStartX;
        var mdy = ts[0].pageY - this.fsStartY;
        if (Math.sqrt(mdx * mdx + mdy * mdy) > 8) this.fsMoved = true;
      } else if (ts.length >= 2) {
        this.fsMoved = true;
      }
      if (ts.length >= 2 && this.fsDrag.dist) {
        var dx = ts[0].pageX - ts[1].pageX;
        var dy = ts[0].pageY - ts[1].pageY;
        var d = Math.sqrt(dx * dx + dy * dy);
        this.fsScale = this.fsDrag.scale * (d / this.fsDrag.dist);
        this.clampFs();
      } else if (ts.length === 1 && this.fsDrag.sx !== undefined) {
        this.fsX = this.fsDrag.sx + (ts[0].pageX - this.fsDrag.x);
        this.fsY = this.fsDrag.sy + (ts[0].pageY - this.fsDrag.y);
        this.updateFsText();
      }
    },

    onFsTouchEnd: function (e) {
      this.fsSawTouch = true;
      this.fsDrag = null;
      // 兜底：有些固件根本不派发 touchmove，只能靠 touchend 的落点与起点比较判定"滑过"
      var ts = (e && (e.changedTouches || e.touches)) || [];
      if (!this.fsMoved && this.fsStartSet && ts.length === 1) {
        var edx = ts[0].pageX - this.fsStartX;
        var edy = ts[0].pageY - this.fsStartY;
        if (Math.sqrt(edx * edx + edy * edy) > 8) this.fsMoved = true;
      }
      var moved = this.fsMoved;
      var dur = this.fsStartT ? (Date.now() - this.fsStartT) : 0;
      var hadTouch = this.fsStartSet;

      if (moved) {
        // 指针抬起后系统还会补一次 click，这里把它标成"要吞掉"
        this.fsLastMove = Date.now();
        this.fsSuppress = true;
        var self = this;
        if (this.fsSupTimer) clearTimeout(this.fsSupTimer);
        // 万一设备不发那次 click，300ms 后自动复位，避免下次点关闭无效
        this.fsSupTimer = setTimeout(function () {
          self.fsSuppress = false;
          self.fsSupTimer = null;
        }, 300);
      } else if (hadTouch && dur > 0 && dur < 700) {
        // 真轻点（没位移、不是长按）才关闭预览 —— 关闭逻辑从 click 挪到这里，
        // 这样无论设备补不补合成 click、补得多晚，滑动都绝不会触发关闭。
        this.closeFullscreen();
      }
      console.warn('[RP] fs touch end moved=' + moved + ' dur=' + dur);
      this.fsMoved = false;
      this.fsStartSet = false;
      this.fsStartT = 0;
    },

    // ============ 帮助 ============
    showHelp: function () { this.helpShow = true; },
    closeHelp: function () { this.helpShow = false; },

    // ============ 探测 loli bridge 模块 ============
    probeBridge: function () {
      var b = null;
      try { b = bridge; } catch (e) { console.warn('[RP] BRIDGE 取不到: ' + e); }
      if (!b) { console.warn('[RP] BRIDGE 不可用'); return; }

      console.warn('[RP] BRIDGE 类型=' + typeof b);

      var mods = [];
      try { for (var k in b) { mods[mods.length] = k; } } catch (e) {}
      console.warn('[RP] BRIDGE 模块[' + mods.length + ']: ' + mods.join('|'));

      for (var i = 0; i < mods.length; i++) {
        var name = mods[i];
        var m = null;
        try { m = b[name]; } catch (e) { continue; }
        if (m && typeof m === 'object') {
          var ms = [];
          try { for (var k2 in m) { ms[ms.length] = k2; } } catch (e) {}
          console.warn('[RP] BR ' + name + '[' + ms.length + ']: ' + ms.join(','));
        } else {
          console.warn('[RP] BR ' + name + ' = ' + typeof m);
        }
      }
      this.__bridge = b;
    },

    // 用 bridge 把缓存文件复制到相册
    saveViaBridge: function (cachePath) {
      var b = this.__bridge || null;
      if (!b) { try { b = bridge; } catch (e) {} }
      if (!b) { console.warn('[RP] saveViaBridge: bridge 不可用'); return false; }

      var name = 'rp_' + Date.now() + '.jpg';
      var dst = '/userdisk/Pictures/' + name;

      // 依次尝试 Files.cp / cp / Shell.exec
      var tries = [];
      if (b.Files && typeof b.Files.cp === 'function') tries.push(['Files.cp', b.Files, b.Files.cp]);
      if (typeof b.cp === 'function') tries.push(['bridge.cp', b, b.cp]);
      if (b.Shell && typeof b.Shell.execAsync === 'function') tries.push(['Shell.execAsync', b.Shell, b.Shell.execAsync]);
      if (b.Shell && typeof b.Shell.exec === 'function') tries.push(['Shell.exec', b.Shell, b.Shell.exec]);

      for (var i = 0; i < tries.length; i++) {
        var lab = tries[i][0], owner = tries[i][1], fn = tries[i][2];
        try {
          var arg;
          if (lab.indexOf('Shell') === 0) {
            arg = 'cp "' + cachePath + '" "' + dst + '"';
          } else if (lab === 'Files.cp' || lab === 'bridge.cp') {
            arg = { from: cachePath, to: dst };
          }
          var r = fn.call(owner, arg);
          console.warn('[RP] SAVE [' + lab + '] ret=' + safeStr(r).slice(0, 160));
          if (r && typeof r.then === 'function') {
            (function (L) {
              r.then(function (v) {
                console.warn('[RP] SAVE [' + L + '] ok ' + safeStr(v).slice(0, 160));
              })['catch'](function (e) {
                console.warn('[RP] SAVE [' + L + '] rej ' + e);
              });
            })(lab);
          }
          return true;
        } catch (e) {
          console.warn('[RP] SAVE [' + lab + '] throw ' + e);
        }
      }
      return false;
    },

    // 点击图片切换填充方式：contain -> cover -> contain
    toggleFit: function () {
      this.fitMode = (this.fitMode === 'contain') ? 'cover' : 'contain';
      console.warn('[RP] fit=' + this.fitMode);
    },

    noop: function () {}
  }
};

// ================= 样式（逻辑宽 1020）=================
// ================= 样式（逻辑宽 1020，2.15.6 视觉语言）=================
var style_0 = { '_': {
  root: { width: '1020px', height: '100%', backgroundColor: '#f0f0f2',
          display: 'flex', flexDirection: 'column', fontSize: '13px',
          color: '#34495e' },

  // ---- 顶栏：白底 44px，底部 1px 分隔线（官方同款） ----
  topbar: { width: '1020px', height: '44px', backgroundColor: '#ffffff',
            display: 'flex', flexDirection: 'row', alignItems: 'center',
            paddingLeft: '12px', paddingRight: '12px',
            borderBottomWidth: '1px', borderBottomColor: '#d9d9de' },
  title: { flex: 1, fontSize: '18px', color: '#17171a', fontWeight: 'bold' },
  topbarBtn: { height: '28px', paddingLeft: '10px', paddingRight: '10px',
               marginLeft: '8px', backgroundColor: '#f0f0f2', borderRadius: '4px',
               display: 'flex', alignItems: 'center', justifyContent: 'center' },
  topbarBtnText: { fontSize: '12px', color: '#6f7078' },
  topbarBtnOn: { backgroundColor: '#34495e' },
  topbarBtnTextOn: { fontSize: '12px', color: '#ffffff', fontWeight: 'bold' },

  // ---- 图源标签：白底一行，选中项 2px 下划线 ----
  tabs: { width: '1020px', height: '40px', backgroundColor: '#ffffff',
          display: 'flex', flexDirection: 'row', alignItems: 'center',
          paddingLeft: '6px', borderBottomWidth: '1px',
          borderBottomColor: '#d9d9de' },
  tab: { height: '40px', paddingLeft: '10px', paddingRight: '10px',
         marginRight: '2px', display: 'flex', alignItems: 'center',
         justifyContent: 'center', borderBottomWidth: '2px',
         borderBottomColor: 'rgba(0,0,0,0)' },
  tabOn: { borderBottomColor: '#17171a' },
  tabOff: { borderBottomColor: 'rgba(0,0,0,0)' },
  tabText: { fontSize: '13px', color: '#727272' },
  tabTextOn: { fontSize: '13px', color: '#17171a', fontWeight: 'bold' },
  tabTextOff: { fontSize: '13px', color: '#727272' },

  // ---- 主体：浅灰底，左图 + 右设置 ----
  body: { width: '1020px', height: '200px', display: 'flex',
          flexDirection: 'row', paddingTop: '8px', paddingLeft: '10px',
          paddingRight: '10px', paddingBottom: '8px' },
  left: { flex: 1, height: '100%', marginRight: '10px',
          display: 'flex', flexDirection: 'column' },
  imgBox: { width: '100%', height: '150px', backgroundColor: '#ffffff',
            borderRadius: '5px', borderWidth: '1px', borderStyle: 'solid',
            borderColor: '#d9d9de', display: 'flex', overflow: 'hidden',
            position: 'relative' },
  imgNotice: { width: '100%', fontSize: '12px', color: '#727272',
               textAlign: 'center', lineHeight: '18px' },
  noticeLine: { fontSize: '11px', color: '#727272', marginTop: '4px' },
  imgPlaceholder: { width: '100%', height: '150px', fontSize: '13px',
                    color: '#727272', textAlign: 'center' },
  stageImg: { width: '100%', height: '150px' },
  fullscreenImg: { width: '100%', height: '100%' },
  loadingText: { width: '100%', height: '150px', fontSize: '13px',
                 color: '#727272', textAlign: 'center' },
  waitWrap: { position: 'absolute', top: '58px', left: '0px', width: '100%',
              alignItems: 'center', justifyContent: 'center',
              display: 'flex' },
  waitText: { fontSize: '12px', color: '#ffffff', backgroundColor: '#34495e',
              borderRadius: '4px', paddingTop: '4px', paddingBottom: '4px',
              paddingLeft: '10px', paddingRight: '10px' },

  // ---- 图注：左「状态」右「说明」，说明限宽 35%（官方 meta-row） ----
  metaRow: { width: '100%', height: '22px', marginTop: '6px',
             display: 'flex', flexDirection: 'row', alignItems: 'center' },
  metaStatus: { flex: 1, fontSize: '12px', color: '#727272' },
  metaText: { maxWidth: '35%', fontSize: '12px', color: '#727272',
              textAlign: 'right', overflow: 'ellipsis' },

  // ---- 右侧设置面板 ----
  right: { width: '240px', height: '100%', backgroundColor: '#ffffff',
           borderRadius: '5px', borderWidth: '1px', borderStyle: 'solid',
           borderColor: '#d9d9de', display: 'flex', flexDirection: 'column',
           paddingTop: '8px', paddingLeft: '10px', paddingRight: '10px',
           paddingBottom: '8px' },
  settingsHead: { height: '22px', marginBottom: '4px', display: 'flex',
                  flexDirection: 'row', alignItems: 'center',
                  justifyContent: 'space-between' },
  settingsTitle: { flex: 1, fontSize: '13px', color: '#17171a',
                   fontWeight: 'bold' },
  settingsClose: { width: '22px', height: '22px', backgroundColor: '#f0f0f2',
                   borderRadius: '4px', display: 'flex', alignItems: 'center',
                   justifyContent: 'center' },
  settingsCloseText: { fontSize: '12px', color: '#6f7078' },

  fieldRow: { width: '100%', marginBottom: '6px', display: 'flex',
              flexDirection: 'row', alignItems: 'center' },
  fieldLabel: { width: '56px', fontSize: '12px', color: '#727272' },
  selectBox: { flex: 1, display: 'flex', flexDirection: 'row', flexWrap: 'wrap' },
  opt: { height: '24px', paddingLeft: '7px', paddingRight: '7px',
         marginRight: '4px', marginBottom: '4px', borderRadius: '4px',
         borderWidth: '1px', borderStyle: 'solid',
         display: 'flex', alignItems: 'center', justifyContent: 'center' },
  optOn: { backgroundColor: '#34495e', borderColor: '#34495e' },
  optOff: { backgroundColor: '#ffffff', borderColor: '#d9d9de' },
  optText: { fontSize: '12px' },
  optTextOn: { fontSize: '12px', color: '#ffffff' },
  optTextOff: { fontSize: '12px', color: '#34495e' },
  inputBox: { flex: 1, height: '26px', backgroundColor: '#ffffff',
              borderWidth: '1px', borderStyle: 'solid', borderColor: '#d9d9de',
              borderRadius: '4px', display: 'flex',
              alignItems: 'center', paddingLeft: '8px' },
  inputValue: { fontSize: '12px', color: '#34495e' },

  // ---- 按钮 ----
  actions: { width: '100%', display: 'flex', flexDirection: 'row',
             marginTop: '2px', alignItems: 'center' },
  btn: { height: '32px', borderRadius: '5px', marginRight: '6px',
         borderWidth: '1px', borderStyle: 'solid', borderColor: '#d9d9de',
         display: 'flex', alignItems: 'center', justifyContent: 'center',
         paddingLeft: '10px', paddingRight: '10px' },
  btnMain: { backgroundColor: '#ffffff', borderColor: '#34495e' },
  btnSub: { backgroundColor: '#f0f0f2', borderColor: '#d9d9de' },
  btnText: { fontSize: '13px', color: '#34495e', fontWeight: 'bold' },
  btnPrimary: { backgroundColor: '#34495e', borderColor: '#34495e' },
  btnPrimaryText: { fontSize: '13px', color: '#ffffff', fontWeight: 'bold' },
  helpBtn: { width: '32px', height: '32px', backgroundColor: '#f0f0f2',
             borderRadius: '5px', borderWidth: '1px', borderStyle: 'solid',
             borderColor: '#d9d9de', display: 'flex',
             alignItems: 'center', justifyContent: 'center' },
  helpQ: { fontSize: '14px', color: '#34495e', fontWeight: 'bold' },

  // ---- 展开/收起设置（官方 expand-bar） ----
  expandBar: { width: '100%', height: '24px', display: 'flex',
               flexDirection: 'row', alignItems: 'center',
               justifyContent: 'flex-end' },
  expandBtn: { height: '22px', paddingLeft: '8px', paddingRight: '8px',
               backgroundColor: '#ffffff', borderWidth: '1px',
               borderStyle: 'solid', borderColor: '#d9d9de',
               borderRadius: '4px', display: 'flex', alignItems: 'center',
               justifyContent: 'center' },
  expandText: { fontSize: '11px', color: '#727272' },

  // ---- 帮助弹层 ----
  helpModal: { position: 'absolute', top: '0px', left: '0px',
               width: '1020px', height: '100%',
               backgroundColor: 'rgba(0,0,0,0.5)',
               display: 'flex', alignItems: 'center', justifyContent: 'center' },
  helpPanel: { width: '720px', backgroundColor: '#ffffff', borderRadius: '6px',
               paddingTop: '14px', paddingLeft: '18px',
               paddingRight: '18px', paddingBottom: '14px',
               display: 'flex', flexDirection: 'column' },
  helpTitle: { fontSize: '15px', color: '#17171a', fontWeight: 'bold',
               marginBottom: '10px' },
  helpBody: { display: 'flex', flexDirection: 'column', marginBottom: '12px' },
  helpLine: { fontSize: '12px', color: '#34495e', lineHeight: '20px',
              marginBottom: '3px' },
  helpClose: { height: '34px', backgroundColor: '#34495e', borderRadius: '5px',
               display: 'flex', alignItems: 'center', justifyContent: 'center' },
  helpCloseText: { fontSize: '13px', color: '#ffffff', fontWeight: 'bold' },

  // ---- 保存询问 ----
  askModal: { position: 'absolute', top: '0px', left: '0px',
              width: '1020px', height: '100%',
              backgroundColor: 'rgba(0,0,0,0.5)',
              display: 'flex', alignItems: 'center', justifyContent: 'center' },
  askPanel: { width: '640px', backgroundColor: '#ffffff', borderRadius: '6px',
              paddingTop: '14px', paddingLeft: '18px',
              paddingRight: '18px', paddingBottom: '14px',
              display: 'flex', flexDirection: 'column' },
  askTitle: { fontSize: '15px', color: '#17171a', fontWeight: 'bold',
              marginBottom: '12px' },
  askRow: { display: 'flex', flexDirection: 'row', justifyContent: 'flex-end' },
  askBtn: { height: '32px', borderRadius: '5px', marginLeft: '8px',
            borderWidth: '1px', borderStyle: 'solid', borderColor: '#d9d9de',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            paddingLeft: '12px', paddingRight: '12px' },
  askMain: { backgroundColor: '#34495e', borderColor: '#34495e' },
  askWait: { backgroundColor: '#ffffff', borderColor: '#d9d9de' },
  askCancel: { backgroundColor: '#f0f0f2', borderColor: '#d9d9de' },
  askText: { fontSize: '13px', color: '#34495e', fontWeight: 'bold' },

  // ---- 全屏预览 ----
  fullscreenLayer: { position: 'absolute', top: '0px', left: '0px',
                     width: '1020px', height: '100%', backgroundColor: '#111114',
                     display: 'flex', flexDirection: 'column' },
  fsBar: { width: '100%', height: '40px', backgroundColor: 'rgba(0,0,0,0.5)',
           display: 'flex', flexDirection: 'row', alignItems: 'center',
           paddingLeft: '10px', paddingRight: '10px' },
  fsZoomText: { width: '20%', fontSize: '13px', color: '#dddddd' },
  fsStatusText: { width: '42%', fontSize: '12px', color: '#8892a0',
                  overflow: 'ellipsis' },
  fsBtns: { flex: 1, display: 'flex', flexDirection: 'row',
            alignItems: 'center', justifyContent: 'flex-end' },
  fsBtn: { height: '26px', minWidth: '40px', paddingLeft: '8px',
           paddingRight: '8px', backgroundColor: '#26292d', borderRadius: '4px',
           marginLeft: '6px', display: 'flex', alignItems: 'center',
           justifyContent: 'center' },
  fsBtnOn: { backgroundColor: '#26292d' },
  fsBtnOff: { backgroundColor: '#26292d' },
  fsBtnReset: { backgroundColor: '#26292d' },
  fsBtnSave: { backgroundColor: '#34495e' },
  fsBtnSaveText: { fontSize: '12px', color: '#ffffff', fontWeight: 'bold' },
  fsBtnClose: { backgroundColor: '#4a4f57' },
  fsBtnText: { fontSize: '12px', color: '#ffffff' },
  fsStage: { width: '1020px', height: '100%', overflow: 'hidden',
             display: 'flex', alignItems: 'center', justifyContent: 'center' },
  fsCanvas: { width: '1020px', height: '100%',
              display: 'flex', alignItems: 'center', justifyContent: 'center' },

  // ---- 搜索结果墙（浅色，官方 search-results 风格） ----
  searchModal: { position: 'absolute', top: '0px', left: '0px',
                 width: '1020px', height: '100%', backgroundColor: '#f0f0f2',
                 display: 'flex', flexDirection: 'column' },
  searchBar: { width: '100%', height: '40px', backgroundColor: '#ffffff',
               display: 'flex', flexDirection: 'row', alignItems: 'center',
               paddingLeft: '10px', paddingRight: '10px',
               borderBottomWidth: '1px', borderBottomColor: '#d9d9de' },
  searchTitle: { flex: 1, fontSize: '14px', color: '#17171a', fontWeight: 'bold' },
  searchTip: { fontSize: '11px', color: '#727272', paddingLeft: '10px',
               paddingRight: '10px', paddingTop: '6px', paddingBottom: '2px' },
  searchGrid: { width: '1020px', flex: 1, display: 'flex',
                flexDirection: 'row', flexWrap: 'wrap',
                paddingLeft: '8px', paddingTop: '6px', overflow: 'hidden' },
  sTile: { width: '158px', height: '112px', marginRight: '8px', marginBottom: '8px',
           borderRadius: '4px', backgroundColor: '#ffffff',
           borderWidth: '2px', borderStyle: 'solid',
           borderColor: 'rgba(0,0,0,0)' },
  sTileOn: { borderColor: '#34495e' },
  sTileImg: { width: '100%', height: '100%' },
  sTileNo: { fontSize: '11px', color: '#34495e' },

  // ---- 相册（深色看图器） ----
  galleryModal: { position: 'absolute', top: '0px', left: '0px',
                  width: '1020px', height: '100%',
                  backgroundColor: 'rgba(0,0,0,0.92)',
                  display: 'flex', flexDirection: 'column' },
  galleryBar: { width: '100%', height: '40px', backgroundColor: '#191a1d',
                display: 'flex', flexDirection: 'row', alignItems: 'center',
                paddingLeft: '10px', paddingRight: '10px' },
  galleryTitle: { flex: 1, fontSize: '14px', color: '#ffffff', fontWeight: 'bold' },
  galleryBtn: { height: '28px', paddingLeft: '10px', paddingRight: '10px',
                marginLeft: '6px', borderRadius: '4px', backgroundColor: '#2b2e33',
                display: 'flex', alignItems: 'center', justifyContent: 'center' },
  galleryBtnDanger: { backgroundColor: '#7d2a2a' },
  galleryBtnOn: { backgroundColor: '#34495e' },
  galleryBtnText: { fontSize: '12px', color: '#ffffff' },
  galleryStage: { width: '1020px', flex: 1, display: 'flex',
                  alignItems: 'center', justifyContent: 'center',
                  overflow: 'hidden' },
  galleryImg: { width: '100%', height: '100%' },
  galleryCanvas: { width: '100%', height: '100%', display: 'flex',
                   alignItems: 'center', justifyContent: 'center' },
  galleryFoot: { width: '100%', height: '48px', backgroundColor: '#191a1d',
                 display: 'flex', flexDirection: 'row', alignItems: 'center',
                 paddingLeft: '10px', paddingRight: '10px' },
  galleryInfo: { flex: 1, fontSize: '12px', color: '#b9bcc2' },
  galleryNav: { width: '48px', height: '32px', backgroundColor: '#2b2e33',
                borderRadius: '4px', marginLeft: '6px',
                display: 'flex', alignItems: 'center', justifyContent: 'center' },
  galleryNavText: { fontSize: '16px', color: '#ffffff', fontWeight: 'bold' },
  galleryZoomBtn: { width: '40px', height: '32px', backgroundColor: '#2b2e33',
                    borderRadius: '4px', marginRight: '6px',
                    display: 'flex', alignItems: 'center', justifyContent: 'center' },
  galleryZoomLabel: { width: '56px', height: '32px', marginRight: '6px',
                      display: 'flex', alignItems: 'center', justifyContent: 'center' },
  galleryZoomLabelText: { fontSize: '12px', color: '#ffffff' },
  // 选图栏压低：40px，缩略格 48×30
  galleryThumbs: { width: '100%', height: '40px', display: 'flex',
                   flexDirection: 'row', alignItems: 'center',
                   paddingLeft: '10px', paddingRight: '10px',
                   backgroundColor: '#141517' },
  galleryThumb: { width: '48px', height: '28px', borderRadius: '3px',
                  marginRight: '6px', backgroundColor: '#2b2e33',
                  display: 'flex', alignItems: 'center', justifyContent: 'center' },
  galleryThumbOn: { backgroundColor: '#34495e' },
  galleryThumbText: { fontSize: '11px', color: '#ffffff' },
  galleryMsg: { fontSize: '14px', color: '#b9bcc2' },
  galleryDelModal: { position: 'absolute', top: '0px', left: '0px',
                     width: '1020px', height: '100%',
                     backgroundColor: 'rgba(0,0,0,0.6)',
                     display: 'flex', alignItems: 'center', justifyContent: 'center' },
  galleryDelPanel: { width: '520px', backgroundColor: '#ffffff', borderRadius: '6px',
                     paddingTop: '16px', paddingLeft: '16px', paddingRight: '16px',
                     paddingBottom: '16px', display: 'flex', flexDirection: 'column' },
  galleryDelTitle: { fontSize: '14px', color: '#17171a', fontWeight: 'bold',
                     marginBottom: '14px' },
  galleryDelRow: { display: 'flex', flexDirection: 'row', justifyContent: 'flex-end' }
} };

var render = function () {
  var _vm = this;
  var _h = _vm.$createElement;
  var _c = _vm._self._c || _h;

  // ---- 顶栏：标题 + 说明 + 换一张（2.15.6 顶栏） ----
  var topTitle = _c('text', { staticClass: ['title'] }, [
    _vm._v('随机图 · ' + _vm._s(_vm.curSource.name))
  ]);
  var topHelp = _c('div', {
    staticClass: ['topbarBtn'],
    on: { click: function () { _vm.showHelp(); } }
  }, [
    _c('text', { staticClass: ['topbarBtnText'],
                 on: { click: function () { _vm.showHelp(); } } }, [_vm._v('说明')])
  ]);
  var topFetch = _c('div', {
    staticClass: ['topbarBtn', 'topbarBtnOn'],
    on: { click: function () { _vm.fetchImage(); } }
  }, [
    _c('text', { staticClass: ['topbarBtnTextOn'],
                 on: { click: function () { _vm.fetchImage(); } } },
      [_vm._v(_vm.busy ? '获取中…' : '换一张')])
  ]);
  var topbar = _c('div', { staticClass: ['topbar'] }, [topTitle, topHelp, topFetch]);

  // ---- 图源标签 ----
  var tabs = [];
  for (var i = 0; i < _vm.sources.length; i++) {
    (function (idx) {
      var on = idx === _vm.curIdx;
      tabs.push(_c('div', {
        staticClass: on ? ['tab', 'tabOn'] : ['tab', 'tabOff'],
        on: { click: function () { _vm.switchSource(idx); } }
      }, [
        _c('text', {
          staticClass: on ? ['tabText', 'tabTextOn'] : ['tabText', 'tabTextOff'],
          on: { click: function () { _vm.switchSource(idx); } }
        }, [_vm._v(_vm.sources[idx].name)])
      ]));
    })(i);
  }
  var tabsRow = _c('div', { staticClass: ['tabs'] }, tabs);

  // ---- 左侧图片区 ----
  var imgBoxChildren = [];
  if (_vm.imgUrl) {
    imgBoxChildren.push(_c('image', {
      key: 'img_' + _vm.imgKey,
      staticClass: ['fullscreenImg'],
      attrs: { src: _vm.imgUrl, resize: 'contain' },
      on: {
        load: function () { _vm.onImgLoad(); },
        error: function () { _vm.onImgError('load'); }
      }
    }));
  } else if (_vm.loading) {
    imgBoxChildren.push(_c('text', { staticClass: ['loadingText'] },
      [_vm._v('加载中…')]));
  } else {
    imgBoxChildren.push(_c('text', { staticClass: ['imgPlaceholder'] },
      [_vm._v(_vm.imgHint)]));
  }
  if (_vm.waiting) {
    imgBoxChildren.push(_c('div', { staticClass: ['waitWrap'] }, [
      _c('text', { staticClass: ['waitText'] }, [_vm._v(_vm.waitText)])
    ]));
  }

  var imgBox = _c('div', {
    staticClass: ['imgBox'],
    on: { click: function () { _vm.openFullscreen(); } }
  }, imgBoxChildren);

  var metaLeft = _c('text', { staticClass: ['metaStatus'] }, [
    _vm._v(_vm.loading ? '加载中…' : (_vm.imgUrl ? '点击图片全屏查看' : '暂无图片'))
  ]);
  var metaRight = _vm.imgMeta
    ? _c('text', { staticClass: ['metaText'] }, [_vm._v(_vm.imgMeta)])
    : _vm._e();
  var metaRow = _c('div', { staticClass: ['metaRow'] }, [metaLeft, metaRight]);

  var left = _c('div', { staticClass: ['left'] }, [imgBox, metaRow]);

  // ---- 右侧参数面板 ----
  var rightChildren = [];
  rightChildren.push(_c('div', { staticClass: ['settingsHead'] }, [
    _c('text', { staticClass: ['settingsTitle'] }, [_vm._v('图片参数')])
  ]));

  var opts = (_vm.curSource.options || []);
  for (var oi = 0; oi < opts.length; oi++) {
    (function (opt) {
      var ctl;
      if (opt.type === 'select') {
        var items = [];
        for (var ii = 0; ii < opt.items.length; ii++) {
          (function (it) {
            var on = ('' + _vm.curCfg[opt.key]) === ('' + it.value);
            items.push(_c('div', {
              staticClass: on ? ['opt', 'optOn'] : ['opt', 'optOff'],
              on: { click: function () { _vm.pickOption(opt.key, it.value); } }
            }, [
              _c('text', {
                staticClass: on ? ['optText', 'optTextOn'] : ['optText', 'optTextOff'],
                on: { click: function () { _vm.pickOption(opt.key, it.value); } }
              }, [_vm._v(it.label)])
            ]));
          })(opt.items[ii]);
        }
        ctl = _c('div', { staticClass: ['selectBox'] }, items);
      } else {
        ctl = _c('div', {
          staticClass: ['inputBox'],
          on: { click: function () { _vm.editField(opt.key); } }
        }, [
          _c('text', { staticClass: ['inputValue'] },
            [_vm._v(_vm.curCfg[opt.key] || opt.placeholder || '')])
        ]);
      }
      rightChildren.push(_c('div', { staticClass: ['fieldRow'] }, [
        _c('text', { staticClass: ['fieldLabel'] }, [_vm._v(opt.label)]),
        ctl
      ]));
    })(opts[oi]);
  }

  var actionBtns = [
    _c('div', { staticClass: ['btn', 'btnPrimary'],
                on: { click: function () { _vm.fetchImage(); } } }, [
      _c('text', { staticClass: ['btnPrimaryText'],
                   on: { click: function () { _vm.fetchImage(); } } },
        [_vm._v('获取图片')])
    ]),
    _c('div', { staticClass: ['btn', 'btnSub'],
                on: { click: function () { _vm.download(); } } }, [
      _c('text', { staticClass: ['btnText'],
                   on: { click: function () { _vm.download(); } } },
        [_vm._v('保存')])
    ]),
    _c('div', { staticClass: ['btn', 'btnSub'],
                on: { click: function () { _vm.toggleSaveDir(); } } }, [
      _c('text', { staticClass: ['btnText'],
                   on: { click: function () { _vm.toggleSaveDir(); } } },
        [_vm._v('相册')])
    ])
  ];
  // 自定义源：网页里解析出多张时，提供「换一张」
  if (_vm.curSource.id === 'custom' && _vm.customCands.length > 1) {
    actionBtns.push(_c('div', { staticClass: ['btn', 'btnSub'],
                on: { click: function () { _vm.customNext(); } } }, [
      _c('text', { staticClass: ['btnText'],
                   on: { click: function () { _vm.customNext(); } } },
        [_vm._v('下一张')])
    ]));
  }
  var actions = _c('div', { staticClass: ['actions'] }, actionBtns);
  rightChildren.push(actions);

  var right = _c('div', { staticClass: ['right'] }, rightChildren);

  var body = _c('div', { staticClass: ['body'] }, [left, right]);

  var children = [topbar, tabsRow, body];

  // ---- 帮助 ----
  if (_vm.helpShow) {
    var lines = [];
    for (var li = 0; li < _vm.helpLines.length; li++) {
      lines.push(_c('text', { staticClass: ['helpLine'] }, [_vm._v(_vm.helpLines[li])]));
    }
    children.push(_c('div', { staticClass: ['helpModal'],
                              on: { click: function () { _vm.closeHelp(); } } }, [
      _c('div', { staticClass: ['helpPanel'] }, [
        _c('text', { staticClass: ['helpTitle'] }, [_vm._v('随机图 · 说明')]),
        _c('div', { staticClass: ['helpBody'] }, lines),
        _c('div', { staticClass: ['helpClose'],
                    on: { click: function () { _vm.closeHelp(); } } }, [
          _c('text', { staticClass: ['helpCloseText'],
                       on: { click: function () { _vm.closeHelp(); } } },
            [_vm._v('知道了')])
        ])
      ])
    ]));
  }

  // ---- 保存询问 ----
  if (_vm.saveAsk) {
    children.push(_c('div', { staticClass: ['askModal'] }, [
      _c('div', { staticClass: ['askPanel'] }, [
        _c('text', { staticClass: ['askTitle'] }, [
          _vm._v('保存到 ' + _vm._s(_vm.saveDir))
        ]),
        _c('div', { staticClass: ['askRow'] }, [
          _c('div', { staticClass: ['askBtn', 'askMain'],
                      on: { click: function () { _vm.saveAskNow(); } } }, [
            _c('text', { staticClass: ['askText'],
                         on: { click: function () { _vm.saveAskNow(); } } },
              [_vm._v('立即保存')])
          ]),
          _c('div', { staticClass: ['askBtn', 'askWait'],
                      on: { click: function () { _vm.saveAskWait(); } } }, [
            _c('text', { staticClass: ['askText'],
                         on: { click: function () { _vm.saveAskWait(); } } },
              [_vm._v('等大图')])
          ]),
          _c('div', { staticClass: ['askBtn', 'askCancel'],
                      on: { click: function () { _vm.saveAskCancel(); } } }, [
            _c('text', { staticClass: ['askText'],
                         on: { click: function () { _vm.saveAskCancel(); } } },
              [_vm._v('取消')])
          ])
        ])
      ])
    ]));
  }

  // ---- 搜索结果墙（多图选择）----
  if (_vm.searchShow) {
    var sTiles = [];
    var sr = _vm.searchResults || [];
    var pickMode = !!_vm.searchPick;
    for (var si = 0; si < sr.length; si++) {
      (function (ix) {
        var on = !!_vm.searchSel[ix];
        var it = sr[ix];
        // 图与数字都用同一个 handler，谁先收到点击都能生效；
        // toggleSearchSel 用「翻转」语义，重复触发等于取消，所以只在多选模式挂它。
        sTiles.push(_c('div', {
          staticClass: on ? ['sTile', 'sTileOn'] : ['sTile', 'sTile'],
          on: {
            click: function () {
              if (_vm.searchPick) _vm.toggleSearchSel(ix);
              else _vm.showSearchItem(ix);
            }
          }
        }, [
          _c('image', {
            key: 's_img_' + ix,
            staticClass: ['sTileImg'],
            attrs: { src: it.thumb || it.full, resize: 'contain' }
          }),
          _c('text', { staticClass: ['sTileNo'] },
            [_vm._v((on ? '✓ ' : '') + (ix + 1))])
        ]));
      })(si);
    }
    var sCount = _vm.searchSelCount();
    children.push(_c('div', { staticClass: ['searchModal'] }, [
      _c('div', { staticClass: ['searchBar'] }, [
        _c('text', { staticClass: ['searchTitle'] },
          [_vm._v('搜索结果 · ' + _vm._s(sr.length) + ' 张' +
                  (sCount ? ' · 已选 ' + _vm._s(sCount) : ''))]),
        _c('div', {
          staticClass: pickMode ? ['topbarBtn', 'topbarBtnOn'] : ['topbarBtn'],
          on: { click: function () { _vm.searchPickMode(); } }
        }, [
          _c('text', { staticClass: pickMode ? ['topbarBtnTextOn'] : ['topbarBtnText'],
                       on: { click: function () { _vm.searchPickMode(); } } },
            [_vm._v(pickMode ? '多选中' : '多选')])
        ]),
        _c('div', { staticClass: ['topbarBtn'],
                    on: { click: function () { _vm.clearSearchSel(); } } }, [
          _c('text', { staticClass: ['topbarBtnText'],
                       on: { click: function () { _vm.clearSearchSel(); } } }, [_vm._v('清空')])
        ]),
        _c('div', { staticClass: ['topbarBtn'],
                    on: { click: function () { _vm.saveSearchSelected(); } } }, [
          _c('text', { staticClass: ['topbarBtnText'],
                       on: { click: function () { _vm.saveSearchSelected(); } } },
            [_vm._v(_vm.searchSaveBusy ? '保存中…' : '保存所选')])
        ]),
        _c('div', { staticClass: ['topbarBtn'],
                    on: { click: function () { _vm.closeSearch(); } } }, [
          _c('text', { staticClass: ['topbarBtnText'],
                       on: { click: function () { _vm.closeSearch(); } } }, [_vm._v('关闭')])
        ])
      ]),
      _c('text', { staticClass: ['searchTip'] },
        [_vm._v(pickMode
          ? '多选模式：点图勾选/取消，再「保存所选」批量落盘'
          : '浏览模式：点图直接看大图；点顶部「多选」可勾选批量保存'
          )]),
      _c('div', { staticClass: ['searchGrid'] }, sTiles)
    ]));
  }

  // ---- 全屏 ----
  if (_vm.fullscreen) {
    children.push(_c('div', { staticClass: ['fullscreenLayer'] }, [
      _c('div', { staticClass: ['fsBar'] }, [
        _c('text', { staticClass: ['fsZoomText'] }, [_vm._v(_vm.fsZoomText)]),
        _c('text', { staticClass: ['fsStatusText'] },
          [_vm._v(_vm.imgMeta || '双指缩放 · 拖动查看')]),
        _c('div', { staticClass: ['fsBtns'] }, [
          _c('div', { staticClass: ['fsBtn', 'fsBtnOn'],
                      on: { click: function () { _vm.zoomIn(); } } }, [
            _c('text', { staticClass: ['fsBtnText'],
                         on: { click: function () { _vm.zoomIn(); } } }, [_vm._v('+')])
          ]),
          _c('div', { staticClass: ['fsBtn', 'fsBtnOn'],
                      on: { click: function () { _vm.zoomOut(); } } }, [
            _c('text', { staticClass: ['fsBtnText'],
                         on: { click: function () { _vm.zoomOut(); } } }, [_vm._v('-')])
          ]),
          _c('div', { staticClass: ['fsBtn', 'fsBtnReset'],
                      on: { click: function () { _vm.zoomReset(); } } }, [
            _c('text', { staticClass: ['fsBtnText'],
                         on: { click: function () { _vm.zoomReset(); } } }, [_vm._v('1:1')])
          ]),
          _c('div', { staticClass: ['fsBtn', 'fsBtnSave'],
                      on: { click: function () { _vm.download(); } } }, [
            _c('text', { staticClass: ['fsBtnSaveText'],
                         on: { click: function () { _vm.download(); } } }, [_vm._v('保存')])
          ]),
          _c('div', { staticClass: ['fsBtn', 'fsBtnClose'],
                      on: { click: function () { _vm.closeFullscreen(); } } }, [
            _c('text', { staticClass: ['fsBtnText'],
                         on: { click: function () { _vm.closeFullscreen(); } } }, [_vm._v('×')])
          ])
        ])
      ]),
      _c('div', {
        staticClass: ['fsStage'],
        on: {
          click: function () { _vm.onFsStageClick(); },
          touchstart: function (e) { _vm.onFsTouchStart(e); },
          touchmove: function (e) { _vm.onFsTouchMove(e); },
          touchend: function (e) { _vm.onFsTouchEnd(e); }
        }
      }, [
        _c('div', { staticClass: ['fsCanvas'], style: _vm.fsCanvasStyle }, [
          _vm.imgUrl ? _c('image', {
            key: 'fs_img_' + _vm.imgKey,
            staticClass: ['fullscreenImg'],
            attrs: { src: _vm.imgUrl, resize: 'contain' }
          }) : _vm._e()
        ])
      ])
    ]));
  }

  // ---- 相册 ----
  if (_vm.galleryShow) {
    var gList = _vm.galleryList || [];
    var gLen = gList.length;
    var gCur = gList[_vm.galleryIdx] || null;

    var gBar = _c('div', { staticClass: ['galleryBar'] }, [
      _c('text', { staticClass: ['galleryTitle'] },
        [_vm._v('相册 · ' + _vm._s(gLen) + ' 张  /userdisk/Favorite/Pictures')]),
      _c('div', { staticClass: ['galleryBtn'],
                  on: { click: function () { _vm.galleryCycleScheme(); } } }, [
        _c('text', { staticClass: ['galleryBtnText'],
                     on: { click: function () { _vm.galleryCycleScheme(); } } },
          [_vm._v('换方式·' + _vm._s(_vm.gallerySchemeName()))])
      ]),
      _c('div', { staticClass: ['galleryBtn'],
                  on: { click: function () { _vm.scanGallery(); } } }, [
        _c('text', { staticClass: ['galleryBtnText'],
                     on: { click: function () { _vm.scanGallery(); } } }, [_vm._v('刷新')])
      ]),
      _c('div', { staticClass: ['galleryBtn', 'galleryBtnDanger'],
                  on: { click: function () { _vm.galleryDelete(); } } }, [
        _c('text', { staticClass: ['galleryBtnText'],
                     on: { click: function () { _vm.galleryDelete(); } } }, [_vm._v('删除')])
      ]),
      _c('div', { staticClass: ['galleryBtn'],
                  on: { click: function () { _vm.closeGallery(); } } }, [
        _c('text', { staticClass: ['galleryBtnText'],
                     on: { click: function () { _vm.closeGallery(); } } }, [_vm._v('关闭')])
      ])
    ]);

    var gStageChild;
    if (_vm.gallerySrc) {
      gStageChild = _c('image', {
        key: 'g_img_' + _vm.galleryKey,
        staticClass: ['galleryImg'],
        attrs: { src: _vm.gallerySrc, resize: 'contain' },
        on: {
          load: function () { _vm.onGalleryLoad(); },
          error: function () { _vm.onGalleryError(); }
        }
      });
    } else {
      gStageChild = _c('text', { staticClass: ['galleryMsg'] },
        [_vm._v(_vm.galleryMsg || '相册为空，先保存一张图片吧')]);
    }
    var gZoomStyle = 'transform: translate(' + Math.round(_vm.galleryX) + 'px, ' +
      Math.round(_vm.galleryY) + 'px) scale(' + _vm.galleryZoom + '); ' +
      'transform-origin: center center;';
    var gCanvas = _c('div', { staticClass: ['galleryCanvas'], style: gZoomStyle }, [gStageChild]);
    var gStage = _c('div', {
      staticClass: ['galleryStage'],
      on: {
        touchstart: function (e) { _vm.onGalleryTouchStart(e); },
        touchmove: function (e) { _vm.onGalleryTouchMove(e); },
        touchend: function (e) { _vm.onGalleryTouchEnd(e); }
      }
    }, [gCanvas]);

    var gInfoTxt = gCur
      ? '(' + _vm._s(_vm.galleryIdx + 1) + '/' + _vm._s(gLen) + ') ' +
        _vm._s(gCur.name) + '  ' + _vm._s(_vm.gallerySizeText(gCur.size)) +
        '  · ±/双指 1-8× · 看不到图点「换方式」'
      : (_vm.galleryMsg || '');
    var gZoomTxt = Math.round(_vm.galleryZoom * 100) + '%';
    var gFoot = _c('div', { staticClass: ['galleryFoot'] }, [
      _c('div', { staticClass: ['galleryZoomBtn'],
                  on: { click: function () { _vm.galleryZoomOut(); } } }, [
        _c('text', { staticClass: ['galleryNavText'],
                     on: { click: function () { _vm.galleryZoomOut(); } } }, [_vm._v('-')])
      ]),
      _c('div', { staticClass: ['galleryZoomLabel'],
                  on: { click: function () { _vm.galleryZoomReset(); } } }, [
        _c('text', { staticClass: ['galleryZoomLabelText'],
                     on: { click: function () { _vm.galleryZoomReset(); } } },
          [_vm._v(gZoomTxt)])
      ]),
      _c('div', { staticClass: ['galleryZoomBtn'],
                  on: { click: function () { _vm.galleryZoomIn(); } } }, [
        _c('text', { staticClass: ['galleryNavText'],
                     on: { click: function () { _vm.galleryZoomIn(); } } }, [_vm._v('+')])
      ]),
      _c('text', { staticClass: ['galleryInfo'] }, [_vm._v(gInfoTxt)]),
      _c('div', { staticClass: ['galleryNav'],
                  on: { click: function () { _vm.galleryStep(-1); } } }, [
        _c('text', { staticClass: ['galleryNavText'],
                     on: { click: function () { _vm.galleryStep(-1); } } }, [_vm._v('‹')])
      ]),
      _c('div', { staticClass: ['galleryNav'],
                  on: { click: function () { _vm.galleryStep(1); } } }, [
        _c('text', { staticClass: ['galleryNavText'],
                     on: { click: function () { _vm.galleryStep(1); } } }, [_vm._v('›')])
      ])
    ]);

    // 缩略导航：只渲染当前附近的编号，避免长列表铺满
    var thumbs = [];
    if (gLen > 1) {
      var start = _vm.galleryIdx - 6;
      if (start < 0) start = 0;
      var end = start + 14;
      if (end > gLen) { end = gLen; start = end - 14; if (start < 0) start = 0; }
      for (var ti = start; ti < end; ti++) {
        (function (ix) {
          var on = ix === _vm.galleryIdx;
          thumbs.push(_c('div', {
            staticClass: on ? ['galleryThumb', 'galleryThumbOn'] : ['galleryThumb'],
            on: { click: function () { _vm.galleryPick(ix); } }
          }, [
            _c('text', { staticClass: ['galleryThumbText'],
                         on: { click: function () { _vm.galleryPick(ix); } } },
              [_vm._v('' + (ix + 1))])
          ]));
        })(ti);
      }
    }
    var gThumbs = _c('div', { staticClass: ['galleryThumbs'] }, thumbs);

    var gModalChildren = [gBar, gStage, gFoot, gThumbs];

    // 删除确认浮层
    if (_vm.galleryDelAsk && gCur) {
      gModalChildren.push(_c('div', { staticClass: ['galleryDelModal'] }, [
        _c('div', { staticClass: ['galleryDelPanel'] }, [
          _c('text', { staticClass: ['galleryDelTitle'] },
            [_vm._v('删除这张图片？ ' + _vm._s(gCur.name))]),
          _c('div', { staticClass: ['galleryDelRow'] }, [
            _c('div', { staticClass: ['askBtn', 'askCancel'],
                        on: { click: function () { _vm.galleryDelConfirm(); } } }, [
              _c('text', { staticClass: ['askText'],
                           on: { click: function () { _vm.galleryDelConfirm(); } } },
                [_vm._v('删除')])
            ]),
            _c('div', { staticClass: ['askBtn', 'askWait'],
                        on: { click: function () { _vm.galleryDelCancel(); } } }, [
              _c('text', { staticClass: ['askText'],
                           on: { click: function () { _vm.galleryDelCancel(); } } },
                [_vm._v('取消')])
            ])
          ])
        ])
      ]));
    }

    children.push(_c('div', { staticClass: ['galleryModal'] }, gModalChildren));
  }

  return _c('div', { staticClass: ['root'] }, children);
};

var staticRenderFns = [];

var _exports = script;
_exports.render = render;
_exports.staticRenderFns = staticRenderFns;
_exports._compiled = true;
_exports._scopeId = 'data-v-rp';
_exports.themes = {};
_exports.style = Object.assign({}, style_0['_']);
_exports.__file = 'pages/index/index.vue';

var IndexComponent = _exports;

class PageIndex extends BasePage {
  constructor() { super(); }
  onLoad(options) {
    super.onLoad(options);
    console.warn('[RP] PageIndex onLoad');
    this.setRootComponent(IndexComponent);
  }
}

export { PageIndex as default };
