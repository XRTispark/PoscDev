// 内联 BasePage，避免模块解析
class PageRes extends $falcon.Page {
  constructor() { super(); this.falconOnTokens = []; }
  on(n, c) { var t = $falcon.on(n, c); this.falconOnTokens.push([t, n]); return t; }
  off(n, c) { $falcon.off(n, c); }
  release() { this.falconOnTokens = []; }
}
class BasePage extends PageRes {
  constructor() { super(); }
  onLoad(o) {}
  onShow() {}
  onHide() {}
  onUnload() {}
  beforeVueInstantiate() {}
}

var script = {
  name: 'index',
  data: function () { return { msg: 'Hello qjsc', n: 0 }; },
  mounted: function () { console.warn('[B] index mounted'); },
  methods: {
    tap: function () { this.n = this.n + 1; console.warn('[B] tap ' + this.n); }
  }
};

var style_0 = { '_': {
  root: { width: '100%', height: '100%', backgroundColor: '#0d1b2a', display: 'flex', flexDirection: 'column', paddingTop: '20px', paddingLeft: '20px' },
  title: { fontSize: '26px', color: '#ffffff', height: '40px' },
  count: { fontSize: '22px', color: '#41b883', height: '34px' },
  btn: { width: '200px', height: '56px', backgroundColor: '#5a8dee', marginTop: '20px', display: 'flex', alignItems: 'center', justifyContent: 'center' },
  btnText: { fontSize: '22px', color: '#ffffff' }
} };

var render = function () {
  var _vm = this;
  var _h = _vm.$createElement;
  var _c = _vm._self._c || _h;
  console.warn('[B] render called');
  return _c('div', { staticClass: ['root'] }, [
    _c('text', { staticClass: ['title'] }, [_vm._v(_vm._s(_vm.msg))]),
    _c('text', { staticClass: ['count'] }, [_vm._v('count = ' + _vm._s(_vm.n))]),
    _c('div', { staticClass: ['btn'], on: { click: function () { _vm.tap(); } } }, [
      _c('text', { staticClass: ['btnText'], on: { click: function () { _vm.tap(); } } }, [_vm._v('TAP +1')])
    ])
  ]);
};

var staticRenderFns = [];
var _exports = script;
_exports.render = render;
_exports.staticRenderFns = staticRenderFns;
_exports._compiled = true;
_exports._scopeId = 'data-v-min';
_exports.themes = {};
_exports.style = Object.assign({}, style_0['_']);
_exports.__file = 'pages/index/index.js';

var IndexComponent = _exports;

class PageIndex extends BasePage {
  constructor() { super(); }
  onLoad(options) {
    super.onLoad(options);
    console.warn('[B] PageIndex onLoad');
    this.setRootComponent(IndexComponent);
    console.warn('[B] setRootComponent ok');
  }
}

export { PageIndex as default };
