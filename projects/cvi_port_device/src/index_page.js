// =====================================================================
// S6P 词典笔 —— 设备端 amr 移植工具
// 界面层（Vue 组件选项对象，由 falcon 框架实例化）
//
// 约定（与设备上已验证的 browser-miniapp 编译产物一致）：
//   render 使用 with(this) + _c/_v/_s/_l 辅助函数
//   视口 960x400 逻辑像素；点击不冒泡，div 与 text 都要绑 @click
// =====================================================================

var __indexComponent = {
  name: 'index',
  staticRenderFns: [],

  data: function () {
    return {
      view: 'list',          // list | detail | done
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
      return n > 7 ? this.logs.slice(n - 7) : this.logs;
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
      var soText = i.soFiles && i.soFiles.length ? i.soFiles.join(', ') : '无';
      return [
        ['应用', i.appName || '?'],
        ['版本', 'v' + (i.version || '?')],
        ['appid', i.appid || '?'],
        ['大小', i.sizeStr || '?'],
        ['文件数', String(i.certCount || 0)],
        ['原生库', soText],
        ['架构', i.soBits ? (i.soBits + '-bit') : '?']
      ];
    },
    verdict: function () {
      if (this.errorMsg) return this.errorMsg;
      if (!this.info) return this.loading ? '正在分析...' : '';
      return this.info.reason;
    },
    portBtnClass: function () {
      return (this.canPort && !this.loading) ? 'btn primary' : 'btn disabled';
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
    // ------------------------------------------------------ 日志
    pushLog: function (msg) {
      var d = new Date();
      var p = function (n) { return n < 10 ? '0' + n : '' + n; };
      var stamp = p(d.getHours()) + ':' + p(d.getMinutes()) + ':' + p(d.getSeconds());
      this.logs.push(stamp + ' ' + msg);
      if (this.logs.length > 200) this.logs.shift();
    },

    setProgress: function (pct, msg) {
      this.progress = pct;
      if (msg) this.stepText = msg;
    },

    // ------------------------------------------------------ 扫描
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
        self.pushLog('找到 ' + list.length + ' 个 .amr');
        if (list.length === 0) {
          self.errorMsg = '未在 ' + SCAN_DIR + ' 找到 .amr 文件';
        }
      }).catch(function (e) {
        self.scanning = false;
        self.errorMsg = '扫描失败: ' + (e && e.message ? e.message : e);
        self.pushLog(self.errorMsg);
      });
    },

    // ------------------------------------------------------ 选中 -> 体检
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
          self.errorMsg = '体检失败: ' + (e && e.message ? e.message : e);
          self.pushLog(self.errorMsg);
        });
    },

    // ------------------------------------------------------ 移植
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
        onProgress: function (pct, msg) { self.setProgress(pct, msg); },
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
        self.errorMsg = (e && e.message ? e.message : String(e));
        self.stepText = '移植失败';
        self.pushLog('失败: ' + self.errorMsg);
      });
    },

    // ------------------------------------------------------ 导航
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
      if (this.loading) return;
      this.scan();
    },

    outputName: function () {
      var p = this.outputPath || '';
      var a = p.split('/');
      return a[a.length - 1];
    }
  },

  // ================================================================ render
  render: function () {
    with (this) {
      return _c('div', { staticClass: 'root' }, [
        // ---- 顶部栏 ----
        _c('div', { staticClass: 'topbar' }, [
          (view === 'list')
            ? _c('text', { staticClass: 'title' }, [_v('CVI 移植工具')])
            : _c('div', { staticClass: 'back-btn', on: { click: backToList } }, [
                _c('text', { staticClass: 'back-txt', on: { click: backToList } }, [_v('< 返回')])
              ]),
          (view === 'list')
            ? _c('div', { staticClass: 'btn', on: { click: refresh } }, [
                _c('text', { staticClass: 'btn-text', on: { click: refresh } }, [_v(scanBtnText)])
              ])
            : _c('text', { staticClass: 'title mid' }, [_v(selectedTitle)])
        ]),

        // ---- 列表视图 ----
        (view === 'list')
          ? _c('div', { staticClass: 'body' }, [
              _c('text', { staticClass: 'summary' }, [_v(listSummary)]),
              _c('div', { staticClass: 'list' },
                _l((files), function (f) {
                  return _c('div', { key: f.path, staticClass: 'row', on: { click: function () { pick(f); } } }, [
                    _c('div', { staticClass: 'row-main', on: { click: function () { pick(f); } } }, [
                      _c('text', { staticClass: 'row-name', on: { click: function () { pick(f); } } }, [_v(f.name)]),
                      _c('text', { staticClass: 'row-sub', on: { click: function () { pick(f); } } }, [_v(f.sizeStr)])
                    ]),
                    _c('div', { staticClass: 'row-go', on: { click: function () { pick(f); } } }, [
                      _c('text', { staticClass: 'row-go-txt', on: { click: function () { pick(f); } } }, [_v('>')])
                    ])
                  ]);
                })
              )
            ])
          : _e(),

        // ---- 详情视图 ----
        (view === 'detail')
          ? _c('div', { staticClass: 'body' }, [
              _c('div', { staticClass: 'info' },
                _l((infoRows), function (r) {
                  return _c('div', { key: r[0], staticClass: 'info-row' }, [
                    _c('text', { staticClass: 'info-k' }, [_v(r[0])]),
                    _c('text', { staticClass: 'info-v' }, [_v(r[1])])
                  ]);
                })
              ),
              _c('text', { staticClass: 'verdict' }, [_v(verdict)]),
              _c('div', { staticClass: 'prog-outer' }, [
                _c('div', { staticClass: 'prog-inner', style: ({ width: progress + '%' }) })
              ]),
              _c('text', { staticClass: 'prog-txt' }, [_v(stepText + '  ' + progressText)]),
              _c('div', { staticClass: portBtnClass, on: { click: doPort } }, [
                _c('text', { staticClass: 'btn-text', on: { click: doPort } },
                  [_v(loading ? '处理中...' : '开始移植')])
              ]),
              _c('div', { staticClass: 'logbox' },
                _l((visibleLogs), function (line, i) {
                  return _c('text', { key: i, staticClass: 'logline' }, [_v(line)]);
                })
              )
            ])
          : _e(),

        // ---- 完成视图 ----
        (view === 'done')
          ? _c('div', { staticClass: 'body' }, [
              _c('text', { staticClass: 'done-ok' }, [_v('已生成 CVI 版本')]),
              _c('text', { staticClass: 'done-name' }, [_v(outputName())]),
              _c('text', { staticClass: 'done-path' }, [_v(outputPath)]),
              _c('text', { staticClass: 'done-meta' }, [_v(outputSizeStr + '   耗时 ' + elapsed + 's')]),
              _c('div', { staticClass: 'actions' }, [
                _c('div', { staticClass: 'btn primary', on: { click: portAnother } }, [
                  _c('text', { staticClass: 'btn-text', on: { click: portAnother } }, [_v('继续移植')])
                ]),
                _c('div', { staticClass: 'btn', on: { click: backToList } }, [
                  _c('text', { staticClass: 'btn-text', on: { click: backToList } }, [_v('返回列表')])
                ])
              ]),
              _c('div', { staticClass: 'logbox' },
                _l((visibleLogs), function (line, i) {
                  return _c('text', { key: i, staticClass: 'logline' }, [_v(line)]);
                })
              )
            ])
          : _e()
      ]);
    }
  },

  mounted: function () {
    var self = this;
    if (self.$nextTick) {
      self.$nextTick(function () { self.scan(); });
    } else {
      self.scan();
    }
  }
};
