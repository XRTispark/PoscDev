// 探针 v4：最小化，先确认能进 mounted
var __probe = {
  name: 'probe',
  data: function () { return { msg: 'init' }; },

  mounted: function () {
    console.warn('[p4] mounted START');
    var lines = [];
    try {
      lines.push('typeof $falcon=' + (typeof $falcon));
    } catch (e) {
      lines.push('$falcon ERR ' + e);
    }
    try {
      lines.push('typeof bridge=' + (typeof bridge));
    } catch (e) {
      lines.push('bridge UNDEF');
    }
    try {
      var jsapi = $falcon.jsapi;
      lines.push('jsapi=' + (typeof jsapi));
      if (jsapi) {
        var n = 0;
        var names = [];
        for (var k in jsapi) {
          n++;
          if (names.length < 40) names.push(k);
        }
        lines.push('jsapi.count=' + n);
        lines.push('jsapi.names=' + names.join(','));
      }
    } catch (e2) {
      lines.push('jsapi ERR ' + e2);
    }

    for (var i = 0; i < lines.length; i++) console.warn('[p4] ' + lines[i]);
    this.msg = 'ok';
  },

  render: function () {
    var _vm = this;
    var _h = _vm.$createElement;
    var _c = _vm._self._c || _h;
    return _c('div', { staticClass: ['root'] }, [
      _c('text', { staticClass: ['t'] }, [_vm._v('p4 ' + _vm.msg)])
    ]);
  }
};

__probe.staticRenderFns = [];
__probe._compiled = true;
__probe._scopeId = 'data-v-probe';
__probe.themes = {};
__probe.style = { root: { width: '960px', height: '400px', backgroundColor: '#000' }, t: { color: '#fff' } };
__probe.__file = 'pages/index/index.js';

var __G2 = (typeof globalThis !== 'undefined') ? globalThis : this;
var __BP = __G2.__BasePage || (typeof $falcon !== 'undefined' ? $falcon.__BasePage : null);

class ProbePage extends __BP {
  constructor() { super(); }
  onLoad(o) {
    super.onLoad(o);
    console.warn('[p4] ProbePage.onLoad, BP=' + (__BP ? __BP.name : 'NULL'));
    this.setRootComponent(__probe);
    console.warn('[p4] setRootComponent done');
  }
}

export { ProbePage as default };
