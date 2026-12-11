// =====================================================================
// index.js —— 页面模块
// ---------------------------------------------------------------------
// 契约（照抄 loli / browser-miniapp 实跑成功的结构）：
//   1. script 对象：data / computed / methods / mounted
//   2. render 独立函数，首行 var _vm = this，用 _vm._self._c
//   3. style_0 为 JS 对象形式样式表
//   4. _exports 组装组件元信息（_compiled/_scopeId/style/__file）
//   5. Page 子类 onLoad 里 setRootComponent(组件)
//   6. export default Page 子类
//
// 本模块不需要 -M（不直接用 bridge），能力都来自 port_core.js。
// =====================================================================

import { B as BasePage } from './base-page.js';
import { scanAmrFiles, analyzeAmr, portAmr, SCAN_DIR } from './port-core.js';

// ---------------------------------------------------------------- script
var script = {
  name: 'index',

  data: function () {
    return {
      view: 'list',
      loading: false,
      scanning: false,
      files: [],
      selected: null,
      info: null,
      progress: 0,
      stepText: '就绪',
      logs: [],
      errorMsg: '',
      canPort: false,
      outputPath: '',
      outputSizeStr: '',
      elapsed: '0',
      cviSoPath: 'libs/installed_cvi_spell.so'
    };
  },

  computed: {
    visibleLogs: function () {
      var n = this.logs.length;
      return n > 5 ? this.logs.slice(n - 5) : this.logs;
    },
    progressText: function () {
      return this.progress + '%';
    },
    selectedTitle: function () {
      return this.selected ? this.selected.name : '体检';
    },
    infoRows: function () {
      var i = this.info;
      if (!i) return [];
      return [
        ['应用', i.appName || '?'],
        ['版本', 'v' + (i.version || '?')],
        ['架构', i.soBits ? (i.soBits + '-bit') : '?'],
        ['文件数', String(i.certCount || 0)],
        ['大小', i.sizeStr || '?']
      ];
    },
    verdict: function () {
      if (this.errorMsg) return this.errorMsg;
      if (!this.info) return this.loading ? '正在分析...' : '';
      return this.info.reason;
    },
    portBtnClass: function () {
      return (this.canPort && !this.loading) ? ['btn', 'primary'] : ['btn', 'disabled'];
    },
    scanBtnText: function () {
      return this.scanning ? '扫描中' : '重新扫描';
    },
    listSummary: function () {
      if (this.errorMsg) return this.errorMsg;
      return '发现 ' + this.files.length + ' 个 amr 包';
    }
  },

  methods: {
    pushLog: function (msg) {
      var d = new Date();
      var p = function (n) { return n < 10 ? '0' + n : '' + n; };
      this.logs.push(p(d.getHours()) + ':' + p(d.getMinutes()) + ':' +
        p(d.getSeconds()) + ' ' + msg);
      if (this.logs.length > 100) this.logs.shift();
      console.warn('[cvi] ' + msg);
    },

    scan: function () {
      var self = this;
      if (self.scanning) return;
      self.scanning = true;
      self.errorMsg = '';
      self.pushLog('扫描 ' + SCAN_DIR + ' ...');
      scanAmrFiles(SCAN_DIR).then(function (list) {
        self.files = list;
        self.scanning = false;
        self.stepText = '就绪';
        self.pushLog('找到 ' + list.length + ' 个 amr');
      }).catch(function (e) {
        self.scanning = false;
        self.errorMsg = '扫描失败: ' + e;
        self.pushLog(self.errorMsg);
      });
    },

    pick: function (file) {
      var self = this;
      if (self.loading) return;
      self.selected = file;
      self.view = 'detail';
      self.loading = true;
      self.info = null;
      self.errorMsg = '';
      self.canPort = false;
      self.progress = 0;
      self.logs = [];
      self.pushLog('打开 ' + file.name);
      analyzeAmr(file.path, function (m) { self.pushLog(m); })
        .then(function (info) {
          self.info = info;
          self.canPort = info.canPort;
          self.loading = false;
          self.stepText = info.canPort ? '可移植' : '不可移植';
          self.pushLog('结论: ' + info.reason);
        })
        .catch(function (e) {
          self.loading = false;
          self.errorMsg = '体检失败: ' + e;
          self.pushLog(self.errorMsg);
        });
    },

    doPort: function () {
      var self = this;
      if (self.loading || !self.canPort) return;
      self.loading = true;
      self.errorMsg = '';
      self.progress = 0;
      self.logs = [];
      self.pushLog('开始移植 ' + self.selected.name);
      var t0 = new Date().getTime();
      portAmr(self.selected.path, self.cviSoPath, {
        onProgress: function (pct, msg) {
          self.progress = pct;
          if (msg) self.stepText = msg;
        },
        onLog: function (m) { self.pushLog(m); }
      }).then(function (res) {
        self.loading = false;
        self.progress = 100;
        self.elapsed = ((new Date().getTime() - t0) / 1000).toFixed(1);
        self.outputPath = res.outputPath;
        self.outputSizeStr = res.outputSizeStr;
        self.view = 'done';
        self.stepText = '移植完成';
        self.pushLog('完成: ' + res.outputPath);
      }).catch(function (e) {
        self.loading = false;
        self.errorMsg = '' + (e && e.message ? e.message : e);
        self.stepText = '移植失败';
        self.pushLog('失败: ' + self.errorMsg);
      });
    },

    backToList: function () {
      if (this.loading) return;
      this.view = 'list';
      this.selected = null;
      this.info = null;
      this.errorMsg = '';
      this.progress = 0;
      this.outputPath = '';
      this.stepText = '就绪';
    },

    portAnother: function () {
      this.backToList();
      this.scan();
    },

    refresh: function () {
      if (!this.loading) this.scan();
    },

    outputName: function () {
      var a = (this.outputPath || '').split('/');
      return a[a.length - 1];
    }
  },

  mounted: function () {
    var self = this;
    console.warn('[cvi] component mounted');
    setTimeout(function () {
      self.scan();
    }, 300);
  }
};

// ---------------------------------------------------------------- render
var render = function () {
  var _vm = this;
  var _h = _vm.$createElement;
  var _c = _vm._self._c || _h;

  var topbar = _c('div', { staticClass: ['topbar'] }, [
    (_vm.view === 'list')
      ? _c('text', { staticClass: ['title'] }, [_vm._v('CVI 移植工具')])
      : _c('div', { staticClass: ['back-btn'], on: { click: _vm.backToList } }, [
        _c('text', { staticClass: ['back-txt'], on: { click: _vm.backToList } }, [_vm._v('< 返回')])
      ]),
    (_vm.view === 'list')
      ? _c('div', { staticClass: ['btn'], on: { click: _vm.refresh } }, [
        _c('text', { staticClass: ['btn-text'], on: { click: _vm.refresh } }, [_vm._v(_vm.scanBtnText)])
      ])
      : _c('text', { staticClass: ['title', 'mid'] }, [_vm._v(_vm.selectedTitle)])
  ]);

  var listView = _c('div', { staticClass: ['body'] }, [
    _c('text', { staticClass: ['summary'] }, [_vm._v(_vm.listSummary)]),
    // nvue 里 div 不可滚动，必须用 scroller 组件（loli 文件管理器同样写法）
    _c('scroller', {
      staticClass: ['list'],
      attrs: { scrollDirection: 'vertical', showScrollbar: 'true' }
    },
      _vm._l((_vm.files), function (f) {
        return _c('div', {
          key: f.path,
          staticClass: ['row'],
          on: { click: function () { _vm.pick(f); } }
        }, [
          _c('div', { staticClass: ['row-main'], on: { click: function () { _vm.pick(f); } } }, [
            _c('text', { staticClass: ['row-name'], on: { click: function () { _vm.pick(f); } } },
              [_vm._v(_vm._s(f.name))]),
            _c('text', { staticClass: ['row-sub'], on: { click: function () { _vm.pick(f); } } },
              [_vm._v(_vm._s(f.sizeStr))])
          ]),
          _c('div', { staticClass: ['row-go'], on: { click: function () { _vm.pick(f); } } }, [
            _c('text', { staticClass: ['row-go-txt'], on: { click: function () { _vm.pick(f); } } },
              [_vm._v('>')])
          ])
        ]);
      })
    )
  ]);

  var detailView = _c('div', { staticClass: ['body'] }, [
    _c('div', { staticClass: ['info'] },
      _vm._l((_vm.infoRows), function (r) {
        return _c('div', { key: r[0], staticClass: ['info-row'] }, [
          _c('text', { staticClass: ['info-k'] }, [_vm._v(_vm._s(r[0]))]),
          _c('text', { staticClass: ['info-v'] }, [_vm._v(_vm._s(r[1]))])
        ]);
      })
    ),
    _c('text', { staticClass: ['verdict'] }, [_vm._v(_vm._s(_vm.verdict))]),
    _c('text', { staticClass: ['prog-txt'] },
      [_vm._v(_vm._s(_vm.stepText) + '  ' + _vm._s(_vm.progressText))]),
    _c('div', { staticClass: _vm.portBtnClass, on: { click: _vm.doPort } }, [
      _c('text', { staticClass: ['btn-text'], on: { click: _vm.doPort } },
        [_vm._v(_vm.loading ? '处理中...' : '开始移植')])
    ]),
    _c('scroller', {
      staticClass: ['logbox'],
      attrs: { scrollDirection: 'vertical', showScrollbar: 'true' }
    },
      _vm._l((_vm.visibleLogs), function (line, i) {
        return _c('text', { key: i, staticClass: ['logline'] }, [_vm._v(_vm._s(line))]);
      })
    )
  ]);

  var doneView = _c('div', { staticClass: ['body'] }, [
    _c('text', { staticClass: ['done-ok'] }, [_vm._v('已生成 CVI 版本')]),
    _c('text', { staticClass: ['done-name'] }, [_vm._v(_vm._s(_vm.outputName()))]),
    _c('text', { staticClass: ['done-path'] }, [_vm._v(_vm._s(_vm.outputPath))]),
    _c('text', { staticClass: ['done-meta'] },
      [_vm._v(_vm._s(_vm.outputSizeStr) + '  耗时 ' + _vm._s(_vm.elapsed) + 's')]),
    _c('div', { staticClass: ['actions'] }, [
      _c('div', { staticClass: ['btn', 'primary'], on: { click: _vm.portAnother } }, [
        _c('text', { staticClass: ['btn-text'], on: { click: _vm.portAnother } }, [_vm._v('继续移植')])
      ]),
      _c('div', { staticClass: ['btn'], on: { click: _vm.backToList } }, [
        _c('text', { staticClass: ['btn-text'], on: { click: _vm.backToList } }, [_vm._v('返回列表')])
      ])
    ]),
    _c('scroller', {
      staticClass: ['logbox'],
      attrs: { scrollDirection: 'vertical', showScrollbar: 'true' }
    },
      _vm._l((_vm.visibleLogs), function (line, i) {
        return _c('text', { key: i, staticClass: ['logline'] }, [_vm._v(_vm._s(line))]);
      })
    )
  ]);

  var body;
  if (_vm.view === 'list') body = listView;
  else if (_vm.view === 'detail') body = detailView;
  else body = doneView;

  return _c('div', { staticClass: ['root'] }, [topbar, body]);
};

var staticRenderFns = [];

// ---------------------------------------------------------------- 样式
var style_0 = {
  _: {
    root: {
      display: 'flex', flexDirection: 'column',
      width: '960px', height: '400px', backgroundColor: '#0d1117'
    },
    topbar: {
      display: 'flex', flexDirection: 'row',
      alignItems: 'center', justifyContent: 'space-between',
      height: '44px', paddingLeft: '14px', paddingRight: '14px',
      backgroundColor: '#161b22'
    },
    title: { fontSize: '17px', color: '#e6edf3' },
    'title.mid': { flex: 1, textAlign: 'center' },
    'back-btn': {
      display: 'flex', alignItems: 'center',
      height: '30px', paddingLeft: '10px', paddingRight: '10px',
      backgroundColor: '#21262d'
    },
    'back-txt': { fontSize: '14px', color: '#8b949e' },
    btn: {
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      height: '32px', paddingLeft: '14px', paddingRight: '14px',
      backgroundColor: '#21262d'
    },
    'btn.primary': { backgroundColor: '#1f6feb' },
    'btn.disabled': { backgroundColor: '#161b22' },
    'btn-text': { fontSize: '14px', color: '#e6edf3' },
    body: {
      flex: 1, display: 'flex', flexDirection: 'column',
      paddingLeft: '14px', paddingRight: '14px',
      paddingTop: '10px', paddingBottom: '8px'
    },
    summary: { fontSize: '13px', color: '#8b949e', marginBottom: '8px' },
    // scroller 必须有确定高度才能滚动（nvue 里 flex:1 不可靠，
    // 这里按 400 视口 - 44 顶栏 - 10/8 padding - 摘要行 估算）
    // scroller 只给高度；不能加 display:flex（与滚动容器语义冲突）
    list: { flex: 1, height: '320px' },
    row: {
      display: 'flex', flexDirection: 'row', alignItems: 'center',
      justifyContent: 'space-between',
      height: '46px', paddingLeft: '10px', paddingRight: '10px',
      marginBottom: '4px', backgroundColor: '#161b22'
    },
    'row-main': { flex: 1, display: 'flex', flexDirection: 'column' },
    'row-name': { fontSize: '14px', color: '#e6edf3' },
    'row-sub': { fontSize: '12px', color: '#8b949e' },
    'row-go': {
      display: 'flex', alignItems: 'center', justifyContent: 'center',
      width: '26px', height: '26px', backgroundColor: '#21262d'
    },
    'row-go-txt': { fontSize: '15px', color: '#8b949e' },
    info: { display: 'flex', flexDirection: 'column', backgroundColor: '#161b22' },
    'info-row': { display: 'flex', flexDirection: 'row', height: '26px', alignItems: 'center' },
    'info-k': { width: '76px', fontSize: '13px', color: '#8b949e' },
    'info-v': { flex: 1, fontSize: '13px', color: '#e6edf3' },
    verdict: { fontSize: '13px', color: '#f0b429', marginTop: '8px', marginBottom: '6px' },
    'prog-txt': { fontSize: '12px', color: '#8b949e', marginBottom: '8px' },
    logbox: {
      flex: 1, height: '120px',
      backgroundColor: '#0a0d12', paddingLeft: '10px', paddingRight: '10px',
      paddingTop: '8px', paddingBottom: '8px', marginTop: '8px'
    },
    logline: { fontSize: '12px', color: '#7d8590' },
    'done-ok': { fontSize: '17px', color: '#3fb950', marginBottom: '6px' },
    'done-name': { fontSize: '15px', color: '#e6edf3', marginBottom: '3px' },
    'done-path': { fontSize: '12px', color: '#8b949e', marginBottom: '3px' },
    'done-meta': { fontSize: '12px', color: '#8b949e', marginBottom: '10px' },
    actions: { display: 'flex', flexDirection: 'row' }
  }
};

// ---------------------------------------------------------------- 组装
const __file = 'pages/index/index.vue';
const _scopeId = 'data-v-cvi';

const _exports = script;
_exports.render = render;
_exports.staticRenderFns = staticRenderFns;
_exports._compiled = true;
_exports._scopeId = _scopeId;
_exports.themes = {};
_exports.style = style_0['_'];
_exports.__file = __file;

var IndexComponent = _exports;

class PageIndex extends BasePage {
  constructor() {
    super();
  }

  onLoad(options) {
    super.onLoad(options);
    console.warn('[cvi] PageIndex.onLoad');
    this.setRootComponent(IndexComponent);
  }
}

export { PageIndex as default };
