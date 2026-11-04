import { BasePage } from './base-page.js'
class App extends $falcon.App {
  constructor() {
    super()
  }

  onLaunch(options) {
    super.onLaunch(options)

    let designWidth = 960
    let screenWidth = 960
    let screenHeight = 266
    try {
      if ($falcon.env && $falcon.env.screenWidth) {
        screenWidth = $falcon.env.screenWidth
        if ($falcon.env.screenHeight) {
          screenHeight = $falcon.env.screenHeight
        }
        designWidth = screenWidth
      }
    } catch (err) {
      console.log('viewport detect failed: ' + err)
    }
    try {
      this.setViewPort(designWidth)
    } catch (err) {
      console.log('setViewPort failed: ' + err)
    }
    this.screenInfo = {
      renderWidth: designWidth,
      renderHeight: screenHeight,
      screenWidth: screenWidth,
      screenHeight: screenHeight,
      designWidth: designWidth
    }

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
    requestAnimationFrame,
    cancelAnimationFrame
  }
} catch (err) {
  console.log(err)
}

try {
  globalThis['process'] = {
    env: {
      NODE_ENV: 'production'
    }
  }
} catch (err) {
  console.log(err)
}

export default App
