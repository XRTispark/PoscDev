// =====================================================================
// scroll_probe.js —— 验证 scroller 是否生效
// 列出 files 并在 mounted 后检查 scroller 节点是否存在
// =====================================================================

import { scanAmrFiles, SCAN_DIR } from './port-core.js';
import { B as BasePage } from './base-page.js';

var G = (typeof globalThis !== 'undefined') ? globalThis : this;

function out(s) { console.warn('[S] ' + s); }

var script = {
  name: 'index',
  data: function () { return { files: [], n: 0, ok: '...' }; },

  mounted: function () {
    var self = this;
    out('mounted');
    scanAmrFiles(SCAN_DIR).then(function (list) {
      out('扫描到 ' + list.length + ' 个');
      self.files = list;
      self.n = list.length;
      // 检查渲染后的节点
      setTimeout(function () {
        try {
          var el = self.$el;
          out('$el: ' + (el ? el.tagName || 'node' : 'null'));
          if (el && el.children) {
            out('children 数: ' + el.children.length);
            for (var i = 0; i < el.children.length && i < 5; i++) {
              var c = el.children[i];
              out('  [' + i + '] ' + (c.tagName || '?') + ' class=' + (c.className || ''));
            }
          }
          // 用 dom 模块查询 scroller
          try {
            var doc = self.$root && self.$root.$options && self.$root.$options.document;
            var sc = null;
            try { sc = G.weex && G.weex.document; } catch (e2) { }
            out('weex.document: ' + (sc ? 'yes' : 'no'));
          } catch (e) { }
          self.ok = 'checked';
        } catch (e) {
          out('检查出错: ' + e);
          self.ok = 'err';
        }
      }, 1200);
    }).catch(function (e) {
      out('扫描失败 ' + e);
      self.ok = 'fail';
    });
  },

  render: function () {
    var _vm = this;
    var _h = _vm.$createElement;
    var _c = _vm._self._c || _h;

    var items = _vm._l((_vm.files), function (f) {
      return _c('div', { key: f.path, staticClass: ['row'] }, [
        _c('text', { staticClass: ['nm'] }, [_vm._v(_vm._s(f.name))]),
        _c('text', { staticClass: ['sz'] }, [_vm._v(_vm._s(f.sizeStr))])
      ]);
    });

    return _c('div', { staticClass: ['root'] }, [
      _c('text', { staticClass: ['hd'] }, [_vm._v('S ' + _vm.n + ' 个 / ' + _vm.ok)]),
      _c('scroller', {
        staticClass: ['sc'],
        attrs: { scrollDirection: 'vertical', showScrollbar: 'true' }
      }, items)
    ]);
  }
};
script.staticRenderFns = [];
script._compiled = true;
script._scopeId = 'data-v-s';
script.themes = {};
script.style = {
  root: { width: '960px', height: '400px', backgroundColor: '#0d1117',
          display: 'flex', flexDirection: 'column' },
  hd: { height: '30px', fontSize: '15px', color: '#e6edf3',
        backgroundColor: '#161b22', paddingLeft: '10px' },
  sc: { flex: 1, height: '360px' },
  row: { display: 'flex', flexDirection: 'row', height: '44px',
         paddingLeft: '10px', paddingRight: '10px',
         backgroundColor: '#161b22', marginBottom: '4px' },
  nm: { flex: 1, fontSize: '14px', color: '#e6edf3' },
  sz: { width: '110px', fontSize: '12px', color: '#8b949e', textAlign: 'right' }
};
script.__file = 'pages/index/index.vue';

var C = script;
var BP = G.__BasePage || (typeof $falcon !== 'undefined' ? $falcon.__BasePage : null);

class PageIndex extends BP {
  constructor() { super(); }
  onLoad(o) { super.onLoad(o); this.setRootComponent(C); }
}
export { PageIndex as default };
