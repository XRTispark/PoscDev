import { B as BasePage } from './base-page-bd62aef9.js'

class App extends $falcon.App {
  /**
   * 构造函数,应用生命周期内只构造一次
   */
  constructor() {
    super();
  }

  /**
   * 应用生命周期:应用启动. 初始化完成时回调,全局只触发一次
   * @param {Object} options 启动参数
   */
  onLaunch(options) {
    super.onLaunch(options);
    console.warn('[browser] onLaunch');

    // 屏幕分辨率适配机制:
    // 当 viewPort 设置 960 时, 所有元素尺寸可按照设计稿为 960px 宽度标准编写
    try {
      this.setViewPort(960);
      console.warn('[browser] setViewPort(960) ok');
    } catch (err) {
      console.warn('[browser] setViewPort failed: ' + err);
    }

    // 设置页面基类,应用全局的 $falcon.Page 将被替换成此处指定的 BasePage.
    // 继承自 $falcon.Page 的页面将继承自改基类.
    $falcon.useDefaultBasePageClass(BasePage);
    console.warn('[browser] useDefaultBasePageClass ok');
  }

  onShow() {
    super.onShow();
    console.warn('[browser] onShow');
  }

  onHide() {
    super.onHide();
  }

  /**
   * 应用生命周期:应用销毁前触发
   */
  onDestroy() {
    super.onDestroy();
    console.warn('[browser] onDestroy');
  }
}

try {
  globalThis['window'] = {
    requestAnimationFrame,
    cancelAnimationFrame
  };
} catch (err) {
  console.warn(err);
}

try {
  globalThis['process'] = {
    env: {
      NODE_ENV: 'production'
    }
  };
} catch (err) {
  console.warn(err);
}

var App$1 = App;

// ---- meta:框架据此创建页面与 Vue 实例,缺了它不会渲染 ----------------------
App$1.meta = {
  "pages": {
    "index": "pages/index/index.js"
  },
  "props": {},
  "options": {
    "style": {
      "lessPaths": [
        "styles"
      ]
    }
  }
};
App$1.meta.name = 'browser';
App$1.meta.version = '1.0.0';
App$1.meta.isSingleJsBundle = false;

$falcon.__AppClazz = App$1;

$falcon.__loadModuleDefault = async function (fileName) {
  if (App$1.__pages && App$1.__pages[fileName]) {
    return App$1.__pages[fileName];
  } else {
    try {
      const pagePath = './' + fileName + '.js';
      let mod = await import(pagePath);
      return mod.default;
    } catch (e) {
      console.warn(e.message, e.stack);
    }
  }
};

export default App$1
