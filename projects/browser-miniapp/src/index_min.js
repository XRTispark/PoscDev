import { B as BasePage } from './base-page-bd62aef9.js';

// 最小主页测试：只渲染书签列表，click 绑定方式逐个试
const BOOKMARKS = [
  { label: 'A', name: 'Alpha', url: 'https://www.ruanyifeng.com/blog/' },
  { label: 'B', name: 'Bravo', url: 'https://www.ruanyifeng.com/blog/' }
];

var script = {
  name: 'index',
  data() {
    return {
      bookmarks: BOOKMARKS
    };
  },
  mounted() {
    console.warn('[min] mounted, bookmarks=' + this.bookmarks.length);
  },
  methods: {
    open(bm) {
      console.warn('[min] open ' + (bm ? bm.name : 'NULL'));
    }
  }
};

var style_0 = { '_': {
  'root': { width: '100%', height: '100%', backgroundColor: '#0d1b2a', display: 'flex', flexDirection: 'column' },
  'title': { fontSize: '20px', color: '#ffffff', height: '30px' },
  'row': {
    display: 'flex', flexDirection: 'row', height: '44px',
    backgroundColor: '#1b263b', alignItems: 'center', marginTop: '4px'
  },
  'label': { width: '60px', fontSize: '16px', color: '#e0e1dd', textAlign: 'center' },
  'name': { fontSize: '16px', color: '#e0e1dd' }
} };

var render = function () {
  var _vm = this;
  var _h = _vm.$createElement;
  var _c = _vm._self._c || _h;

  console.warn('[min] render called');

  var rows = [];
  for (var i = 0; i < _vm.bookmarks.length; i++) {
    rows.push(_c('div', {
      staticClass: ['row'],
      on: { click: function () { _vm.open(_vm.bookmarks[i]); } }
    }, [
      _c('text', { staticClass: ['label'] }, [_vm._v(_vm._s(_vm.bookmarks[i].label))]),
      _c('text', { staticClass: ['name'] }, [_vm._v(_vm._s(_vm.bookmarks[i].name))])
    ]));
  }

  return _c('div', { staticClass: ['root'] }, [
    _c('text', { staticClass: ['title'] }, [_vm._v('MIN TEST')])
  ].concat(rows));
};

var staticRenderFns = [];

const _exports = script;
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
    console.warn('[min] PageIndex.onLoad');
    this.setRootComponent(IndexComponent);
  }
}

export { PageIndex as default };
