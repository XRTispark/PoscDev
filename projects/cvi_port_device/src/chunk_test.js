// =====================================================================
// chunk_test2.js —— 正确路径下测分块（库在 3050 包内）
// =====================================================================

import bridge from 'bridge';

var G = (typeof globalThis !== 'undefined') ? globalThis : this;

function out(s) { console.warn('[C] ' + s); }

// 先自己找库的真实路径
function findLib() {
  return bridge.Shell.execAsync(
    'ls -1 /userdisk/secondary/miniapp/data/mini_app/pkg/8001793132493050/a/libs/*.so 2>/dev/null'
  ).then(function (r) {
    var s = (r && r.output) || '';
    var lines = s.split('\n').filter(function (x) { return x.trim().length > 0; });
    return lines.length ? lines[0].trim() : null;
  });
}

function timed(label, cmd) {
  var t0 = Date.now();
  return bridge.Shell.execAsync(cmd).then(function (r) {
    var s = (r && typeof r.output === 'string') ? r.output : '';
    out(label + ': ' + s.trim().slice(0, 50) + '  (' + (Date.now() - t0) + 'ms)');
    return s;
  });
}

var script = {
  name: 'index',
  data: function () { return { l: '...' }; },
  mounted: function () {
    var self = this;
    out('=== 测试 ===');
    var LIB = null;

    findLib().then(function (p) {
      LIB = p;
      out('库路径: ' + (LIB || 'NOT FOUND'));
      if (!LIB) { self.l = 'no lib'; return null; }
      return timed('库大小', 'wc -c < ' + LIB);
    }).then(function () {
      if (!LIB) return null;
      out('--- 直接取 base64（不经过 wc），看实际返回长度 ---');
      var t0 = Date.now();
      return bridge.Shell.execAsync(
        'dd if=' + LIB + ' bs=98304 count=1 2>/dev/null | base64'
      ).then(function (r) {
        var s = (r && typeof r.output === 'string') ? r.output : '';
        out('96KB base64 -> ' + s.length + ' 字符 (' + (Date.now() - t0) + 'ms)');
        return null;
      });
    }).then(function () {
      if (!LIB) return null;
      var t0 = Date.now();
      return bridge.Shell.execAsync(
        'dd if=' + LIB + ' bs=1048576 count=1 2>/dev/null | base64'
      ).then(function (r) {
        var s = (r && typeof r.output === 'string') ? r.output : '';
        out('1MB base64 -> ' + s.length + ' 字符 (' + (Date.now() - t0) + 'ms)');
        return null;
      });
    }).then(function () {
      if (!LIB) return null;
      // 全库 CRC 一步到位（shell 里做不了 CRC，但可以测传输耗时）
      var t0 = Date.now();
      return bridge.Shell.execAsync(
        'dd if=' + LIB + ' bs=1048576 count=1 2>/dev/null | base64 -w0 2>/dev/null | wc -c'
      ).then(function (r) {
        var s = (r && typeof r.output === 'string') ? r.output : '';
        out('1MB base64|wc -c -> ' + s.trim() + ' (' + (Date.now() - t0) + 'ms)');
        return null;
      });
    }).then(function () {
      out('=== 结束 ===');
      self.l = 'done';
      return null;
    }).catch(function (e) {
      out('ERR ' + e);
      self.l = 'err';
    });
  },
  render: function () {
    var _vm = this;
    var _h = _vm.$createElement;
    var _c = _vm._self._c || _h;
    return _c('div', { staticClass: ['r'] }, [
      _c('text', { staticClass: ['t'] }, [_vm._v('C ' + _vm.l)])
    ]);
  }
};
script.staticRenderFns = [];
script._compiled = true;
script._scopeId = 'data-v-c';
script.themes = {};
script.style = { r: { width: '960px', height: '400px' }, t: { color: '#fff' } };
script.__file = 'pages/index/index.vue';

var C = script;
var BP = G.__BasePage || (typeof $falcon !== 'undefined' ? $falcon.__BasePage : null);

class PageIndex extends BP {
  constructor() { super(); }
  onLoad(o) { super.onLoad(o); this.setRootComponent(C); }
}
export { PageIndex as default };
