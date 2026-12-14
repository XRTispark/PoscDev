import { B as BasePage } from './base-page-bd62aef9.js';

//
//
//
//
//
//
//
//
//
//
//
//
//
//
//
//
//
//
//
//
//
//
//
//
//
//
//
//

const DEFAULT_URL = 'https://m.baidu.com/';
const DEFAULT_BROWSER_MODE = 'native';
const BROWSER_MODES = ['native', 'rotate270'];

function normalizeBrowserMode(value) {
  const mode = `${value || ''}`;
  return BROWSER_MODES.indexOf(mode) >= 0 ? mode : DEFAULT_BROWSER_MODE
}

function normalizeUrl(url) {
  const value = `${url || ''}`.trim();
  if (!value) return DEFAULT_URL
  if (value === 'baidu') return DEFAULT_URL
  if (value === 'bing') return 'https://www.bing.com/'
  if (value.indexOf('://') >= 0 || value.indexOf('about:') === 0 || value.indexOf('file:') === 0) return value
  if (/\s/.test(value) || value.indexOf('.') < 0) {
    return `https://m.baidu.com/s?word=${encodeURIComponent(value)}`
  }
  return `https://${value}`
}

var script = {
  name: 'index',
  data() {
    return {
      busy: false,
      statusText: 'Ready',
      messageText: '准备启动 Direct WPE 浏览器',
      detailText: '',
      selectedMode: DEFAULT_BROWSER_MODE,
    }
  },
  mounted() {
    this.applyPageOptions(this.pageOptions(), false);
  },
  onShow() {
    this.applyPageOptions(this.pageOptions(), true);
  },
  onNewOptions(options) {
    this.applyPageOptions(options || {}, true);
  },
  methods: {
    pageOptions() {
      return this.$page && this.$page.options ? this.$page.options : {}
    },
    applyPageOptions(options, resetTransient) {
      const pageOptions = options || {};
      const wasLaunching = this.busy || this.messageText === '正在进入浏览器';
      this.selectedMode = normalizeBrowserMode(pageOptions.browserMode || this.selectedMode);
      if (resetTransient || this.busy) {
        this.busy = false;
        this.statusText = 'Ready';
        this.messageText = '准备启动 Direct WPE 浏览器';
      }
      if (pageOptions.browserStatus) {
        this.detailText = `${pageOptions.browserStatus}`;
      } else if (resetTransient && wasLaunching) {
        this.detailText = '';
      }
    },
    setMode(mode) {
      this.selectedMode = normalizeBrowserMode(mode);
      this.detailText = '';
    },
    readInitialUrl() {
      const page = this.$page || {};
      const app = typeof $falcon !== 'undefined' && $falcon.$app;
      const candidates = [
        page.loadOptions,
        page.newOptions,
        page.options,
        app && app.launchOptions,
      ];
      for (let i = 0; i < candidates.length; i += 1) {
        const options = candidates[i] || {};
        const raw = options.url || options.href || options.u;
        if (raw) {
          try {
            return normalizeUrl(decodeURIComponent(`${raw}`))
          } catch (err) {
            return normalizeUrl(raw)
          }
        }
      }
      return DEFAULT_URL
    },
    launchBrowser() {
      if (this.busy) return
      this.busy = true;
      this.statusText = 'Starting';
      this.messageText = '正在进入浏览器';
      this.detailText = '';

      try {
        $falcon.navTo('frame', {
          url: this.readInitialUrl(),
          browserMode: this.selectedMode,
          returnPage: 'index',
        });
      } catch (err) {
        const message = err && err.message ? err.message : `${err}`;
        this.statusText = 'Error';
        this.messageText = '浏览器启动失败';
        this.detailText = message;
        console.warn(`launch browser nav failed ${message}`);
        this.busy = false;
      }
    },
  },
};

var style_0 = { "_": {
  "launcher-page": {
    "width": "100vw",
    "height": "100vh",
    "backgroundColor": "#0c1014",
    "color": "#f5f7fa",
    "alignItems": "center",
    "justifyContent": "center",
    "overflow": "hidden"
  },
  "launcher-shell": {
    "backgroundColor": "#0c1014",
    "color": "#f5f7fa",
    "width": "100vw",
    "height": "100vh"
  },
  "topbar": {
    "height": "38px",
    "paddingLeft": "12px",
    "paddingRight": "12px",
    "flexDirection": "row",
    "alignItems": "center",
    "justifyContent": "space-between",
    "backgroundColor": "#151b22"
  },
  "title": {
    "fontSize": "18px",
    "color": "#ffffff"
  },
  "status": {
    "fontSize": "14px",
    "color": "#8fd0ff"
  },
  "content": {
    "paddingLeft": "10px",
    "paddingRight": "10px",
    "paddingTop": "8px"
  },
  "message": {
    "fontSize": "18px",
    "color": "#ffffff"
  },
  "detail": {
    "marginTop": "8px",
    "fontSize": "15px",
    "color": "#ffb4a8"
  },
  "mode-block": {
    "marginTop": "8px"
  },
  "section-label": {
    "fontSize": "13px",
    "color": "#9fb1c0"
  },
  "mode-row": {
    "flexDirection": "row",
    "alignItems": "center",
    "marginTop": "5px"
  },
  "button-row": {
    "flexDirection": "row",
    "alignItems": "center"
  },
  "mode-option": {
    "marginRight": "8px",
    "width": "96px",
    "height": "30px",
    "lineHeight": "30px",
    "textAlign": "center",
    "borderRadius": "6px",
    "fontSize": "14px",
    "color": "#d9e6f2",
    "backgroundColor": "#26323d"
  },
  "mode-option-active": {
    "color": "#081018",
    "backgroundColor": "#8fd0ff"
  },
  "primary-button": {
    "marginTop": "10px",
    "marginRight": "8px",
    "width": "112px",
    "height": "36px",
    "lineHeight": "36px",
    "textAlign": "center",
    "borderRadius": "6px",
    "fontSize": "15px",
    "color": "#081018",
    "backgroundColor": "#79d66b"
  },
  "secondary-button": {
    "marginTop": "10px",
    "marginRight": "8px",
    "width": "112px",
    "height": "36px",
    "lineHeight": "36px",
    "textAlign": "center",
    "borderRadius": "6px",
    "fontSize": "15px",
    "color": "#d9e6f2",
    "backgroundColor": "#26323d"
  }
} };

var render = function (){
var _vm=this;var _h=_vm.$createElement;var _c=_vm._self._c||_h;
  return _c('div', {
    staticClass: ["launcher-page"]
  }, [_c('div', {
    staticClass: ["launcher-shell"]
  }, [_c('div', {
    staticClass: ["topbar"]
  }, [_c('text', {
    staticClass: ["title"]
  }, [_vm._v("WPE Browser")]), _c('text', {
    staticClass: ["status"]
  }, [_vm._v(_vm._s(_vm.statusText))])]), _c('div', {
    staticClass: ["content"]
  }, [_c('text', {
    staticClass: ["message"]
  }, [_vm._v(_vm._s(_vm.messageText))]), (_vm.detailText) ? _c('text', {
    staticClass: ["detail"]
  }, [_vm._v(_vm._s(_vm.detailText))]) : _vm._e(), _c('div', {
    staticClass: ["mode-block"]
  }, [_c('text', {
    staticClass: ["section-label"]
  }, [_vm._v("显示模式")]), _c('div', {
    staticClass: ["mode-row"]
  }, [_c('text', {
    class: _vm.selectedMode === 'native' ? 'mode-option mode-option-active' : 'mode-option',
    on: {
      "click": function($event) {
        return _vm.setMode('native')
      }
    }
  }, [_vm._v("原生模式")]), _c('text', {
    class: _vm.selectedMode === 'rotate270' ? 'mode-option mode-option-active' : 'mode-option',
    on: {
      "click": function($event) {
        return _vm.setMode('rotate270')
      }
    }
  }, [_vm._v("横屏旋转")])])]), _c('div', {
    staticClass: ["button-row"]
  }, [_c('text', {
    staticClass: ["primary-button"],
    on: {
      "click": function($event) {
        return _vm.launchBrowser()
      }
    }
  }, [_vm._v(_vm._s(_vm.busy ? '启动中' : '启动浏览器'))])])])])])
};

var staticRenderFns=[];
render._withStripped = true;
  
const __file = 'src/pages/index/index.vue';
const _scopeId = 'data-v-1badc801';

const _exports = script;

_exports.render = render;
_exports.staticRenderFns = staticRenderFns;
_exports._compiled = true;
_exports._scopeId = _scopeId;
_exports.themes = {};
_exports.style = Object.assign({}, style_0['_']);
_exports.__file = __file;

var IndexComponent = _exports;

class PageIndex extends BasePage {
  onLoad(options) {
    super.onLoad(options);
    this.setRootComponent(IndexComponent);
  }
}

export { PageIndex as default };
