// ===== 极简测试应用 =====
// 用来验证 falcon 框架能否正常启动

var testCounter = 0

var __indexComponent = {
  name: 'index',
  data: function() {
    return {
      message: 'Hello CVI! 测试中...',
      counter: 0
    }
  },
  methods: {
    onClick: function() {
      this.counter++
      this.message = '点击了 ' + this.counter + ' 次'
    }
  },
  render: function() {
    with(this){return _c('div',{staticClass:"page",on:{click:onClick}},[
      _c('text',{staticClass:"title"},[_v(message)]),
      _c('text',{staticClass:"sub"},[_v("点击屏幕测试")])
    ])}
  },
  staticRenderFns: []
}

// ===== BasePage (极简版) =====
class PageRes extends $falcon.Page {
  constructor() {
    super()
  }
}

class BasePage extends PageRes {
  constructor() {
    super()
  }
  onLoad(options) {
    super.onLoad(options)
  }
  onShow() {
    super.onShow()
    if (this.$root && this.$root.onShow) {
      this.$root.onShow()
    }
  }
  onHide() {
    super.onHide()
    if (this.$root && this.$root.onHide) {
      this.$root.onHide()
    }
  }
  onUnload() {
    super.onUnload()
  }
}

// ===== Module loader =====
var __bundleModules = {
  'pages/index/index.vue': function() { return __indexComponent; },
  './base-page.js': function() { return { BasePage: BasePage, default: BasePage }; }
}

globalThis.__loadModuleDefault = function(path) {
  var factory = __bundleModules[path]
  if (factory) return factory()
  return null
}

// ===== App =====
class App extends $falcon.App {
  constructor() {
    super()
  }

  onLaunch(options) {
    super.onLaunch(options)

    // 屏幕适配
    var designWidth = 960
    try {
      if ($falcon.env && $falcon.env.screenWidth) {
        designWidth = $falcon.env.screenWidth
      }
    } catch (e) {}
    try {
      this.setViewPort(designWidth)
    } catch (e) {}

    $falcon.useDefaultBasePageClass(BasePage)
  }

  onShow() {
    super.onShow()
  }

  onHide() {
    super.onHide()
  }

  onDestroy() {
    super.onDestroy()
  }
}

try {
  globalThis['window'] = {
    requestAnimationFrame: requestAnimationFrame,
    cancelAnimationFrame: cancelAnimationFrame
  }
} catch (e) {}

try {
  globalThis['process'] = { env: { NODE_ENV: 'production' } }
} catch (e) {}

globalThis.__app = App
