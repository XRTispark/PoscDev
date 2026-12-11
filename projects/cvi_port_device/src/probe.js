// 最小探针：只做最少的初始化，验证设备能否加载并渲染
var __indexComponent = {
  name: 'index',
  data: function () {
    return { msg: 'PROBE-OK', n: 0 };
  },
  methods: {
    bump: function () {
      this.n = this.n + 1;
    }
  },
  render: function () {
    with (this) {
      return _c('div', { staticClass: 'root' }, [
        _c('text', { staticClass: 't1' }, [_v('探针 ' + msg)]),
        _c('text', { staticClass: 't2' }, [_v('点击 ' + n + ' 次')]),
        _c('div', { staticClass: 'btn', on: { click: bump } }, [
          _c('text', { staticClass: 'btn-t', on: { click: bump } }, [_v('+1')])
        ])
      ]);
    }
  },
  mounted: function () {
    // 设备日志只收 console.warn / console.error（见编译器工具 README）
    console.warn('PROBE mounted ok');
  }
};

function BasePage() {
  $falcon.Page.call(this);
}
BasePage.prototype = Object.create($falcon.Page.prototype);
BasePage.prototype.constructor = BasePage;

function App() {
  $falcon.App.call(this);
}
App.prototype = Object.create($falcon.App.prototype);
App.prototype.constructor = App;

App.prototype.onLaunch = function (options) {
  $falcon.App.prototype.onLaunch.call(this, options);
  try { this.setViewPort(960); } catch (e) { }
  $falcon.useDefaultBasePageClass(BasePage);

  // 官方包的做法：__pages 是「页面路径 -> 页面对象/名字」的映射
  this.__pages = {
    'pages/index/index.vue': __indexComponent
  };

  console.warn('PROBE onLaunch ok, pages=' + Object.keys(this.__pages).length);
};

try {
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = App;
    module.exports.default = App;
  }
} catch (e) { }
