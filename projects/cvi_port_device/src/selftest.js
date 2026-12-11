// =====================================================================
// selftest.js —— 自检模块：自动跑一次 扫描 → 体检 → 移植
// 用于无人值守验证整条链路（设备没有 input 命令，无法脚本点击）
// =====================================================================

import { scanAmrFiles, analyzeAmr, portAmr, SCAN_DIR } from './port-core.js';
import { B as BasePage } from './base-page.js';

var G = (typeof globalThis !== 'undefined') ? globalThis : this;

function out(s) { console.warn('[ST] ' + s); }

var script = {
  name: 'index',
  data: function () { return { line: '自检中...' }; },
  mounted: function () {
    var self = this;
    out('=== 自检开始 ===');

    var t0 = Date.now();
    scanAmrFiles(SCAN_DIR).then(function (list) {
      out('扫描完成: ' + list.length + ' 个包, 耗时 ' + (Date.now() - t0) + 'ms');
      if (!list.length) {
        out('没有找到包，结束');
        self.line = '无包';
        return null;
      }
      // 挑一个 64 位的 X7P 包做移植验证
      var target = null;
      for (var i = 0; i < list.length; i++) {
        if (/test64\.amr$/.test(list[i].name)) { target = list[i]; break; }
      }
      if (!target) target = list[0];
      out('目标: ' + target.name + ' (' + target.sizeStr + ')');

      return analyzeAmr(target.path, function (m) { out('  ' + m); })
        .then(function (info) {
          out('体检: ' + info.reason + ' canPort=' + info.canPort +
            ' bits=' + info.soBits + ' cert=' + info.certCount);
          self.line = '体检完成';
          if (!info.canPort) {
            out('不可移植，结束');
            return null;
          }
          out('=== 开始移植 ===');
          var tp = Date.now();
          // 库由 portAmr 内部通过 resolveCviLib 自动定位（CRC 固定已知）
          return portAmr(target.path, '', {
            onProgress: function (p, m) { out('[' + p + '%] ' + m); },
            onLog: function (m) { out('  ' + m); }
          }).then(function (res) {
            out('=== 移植成功 ===');
            out('输出: ' + res.outputPath);
            out('大小: ' + res.outputSizeStr + '  条目: ' + res.entries);
            out('耗时: ' + (Date.now() - tp) + 'ms');
            self.line = '移植成功';
          });
        });
    }).catch(function (e) {
      out('自检失败: ' + (e && e.message ? e.message : e));
      self.line = '失败';
    });
  },
  render: function () {
    var _vm = this;
    var _h = _vm.$createElement;
    var _c = _vm._self._c || _h;
    return _c('div', { staticClass: ['r'] }, [
      _c('text', { staticClass: ['t'] }, [_vm._v('ST ' + _vm.line)])
    ]);
  }
};
script.staticRenderFns = [];
script._compiled = true;
script._scopeId = 'data-v-st';
script.themes = {};
script.style = { r: { width: '960px', height: '400px', backgroundColor: '#111' },
                 t: { color: '#fff' } };
script.__file = 'pages/index/index.vue';

var C = script;
var BP = G.__BasePage || (typeof $falcon !== 'undefined' ? $falcon.__BasePage : null);

class PageIndex extends BP {
  constructor() { super(); }
  onLoad(o) { super.onLoad(o); this.setRootComponent(C); }
}
export { PageIndex as default };
