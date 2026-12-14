<template>
  <div class="browser">
    <!-- ====== 顶部导航栏 ====== -->
    <div class="topbar">
      <div class="nav-btn" @click="goHome">
        <text class="nav-btn-text" @click="goHome">主页</text>
      </div>
      <div class="url-bar">
        <text class="url-text">{{ displayUrl }}</text>
      </div>
      <div class="nav-btn" @click="reload">
        <text class="nav-btn-text" @click="reload">刷新</text>
      </div>
    </div>

    <!-- ====== 主页：书签列表 ====== -->
    <div v-if="mode === 'home'" class="content">
      <div class="section-header">
        <text class="section-title">书签</text>
      </div>
      <scroller class="bookmark-scroll" scroll-direction="vertical">
        <div v-for="bm in bookmarks" :key="bm.url" class="bm-item" @click="visit(bm)">
          <div class="bm-label-box" @click="visit(bm)">
            <text class="bm-label" @click="visit(bm)">{{ bm.label }}</text>
          </div>
          <div class="bm-info" @click="visit(bm)">
            <text class="bm-name" @click="visit(bm)">{{ bm.name }}</text>
            <text class="bm-url" @click="visit(bm)">{{ bm.url }}</text>
          </div>
        </div>
        <div class="footer-hint">
          <text class="footer-text">点击书签访问网页</text>
        </div>
      </scroller>
    </div>

    <!-- ====== 加载中 ====== -->
    <div v-if="mode === 'loading'" class="content">
      <div class="loading-box">
        <text class="loading-text">加载中...</text>
        <text class="loading-url">{{ currentUrl }}</text>
      </div>
    </div>

    <!-- ====== 网页内容 ====== -->
    <div v-if="mode === 'page'" class="content">
      <scroller class="page-scroll" scroll-direction="vertical">
        <text class="page-content">{{ pageContent }}</text>
      </scroller>
    </div>

    <!-- ====== 错误提示 ====== -->
    <div v-if="mode === 'error'" class="content">
      <div class="error-box">
        <text class="error-title">加载失败</text>
        <text class="error-url">{{ currentUrl }}</text>
        <text class="error-detail">{{ errorMsg }}</text>
        <div class="retry-btn" @click="reload">
          <text class="retry-text" @click="reload">重试</text>
        </div>
      </div>
    </div>

    <!-- ====== 底部快捷栏 ====== -->
    <div class="bottombar">
      <div v-for="bm in quickLinks" :key="bm.url" class="quick-btn" @click="visitQuick(bm)">
        <text class="quick-text" @click="visitQuick(bm)">{{ bm.label }}</text>
      </div>
    </div>
  </div>
</template>

<script>
export default {
  name: 'index',
  data() {
    return {
      mode: 'home',
      currentUrl: '',
      pageContent: '',
      errorMsg: '',
      bookmarks: [
        { label: '百度', name: '百度搜索', url: 'http://www.baidu.com' },
        { label: 'Bing', name: 'Bing搜索', url: 'http://cn.bing.com' },
        { label: '知乎', name: '知乎首页', url: 'http://www.zhihu.com' },
        { label: '微博', name: '微博热搜', url: 'http://m.weibo.cn' },
        { label: 'HN', name: 'Hacker News', url: 'https://news.ycombinator.com' },
        { label: 'GH', name: 'GitHub', url: 'https://github.com' },
        { label: 'MDN', name: 'MDN文档', url: 'https://developer.mozilla.org' },
        { label: '示例', name: 'Example.com', url: 'http://example.com' }
      ],
      quickLinks: [
        { label: '百度', url: 'http://www.baidu.com' },
        { label: 'Bing', url: 'http://cn.bing.com' },
        { label: '知乎', url: 'http://www.zhihu.com' },
        { label: 'HN', url: 'https://news.ycombinator.com' },
        { label: '示例', url: 'http://example.com' }
      ]
    }
  },

  computed: {
    displayUrl() {
      if (this.mode === 'home') return '浏览器主页'
      if (this.mode === 'loading') return '加载中...'
      return this.currentUrl
    }
  },

  methods: {
    goHome() {
      this.mode = 'home'
      this.currentUrl = ''
      this.pageContent = ''
      this.errorMsg = ''
    },

    visit(bm) {
      this.currentUrl = bm.url
      this.mode = 'loading'
      this.pageContent = ''
      this.errorMsg = ''
      this.fetchPage(bm.url)
    },

    visitQuick(bm) {
      this.currentUrl = bm.url
      this.mode = 'loading'
      this.pageContent = ''
      this.errorMsg = ''
      this.fetchPage(bm.url)
    },

    reload() {
      if (this.currentUrl) {
        this.mode = 'loading'
        this.pageContent = ''
        this.errorMsg = ''
        this.fetchPage(this.currentUrl)
      }
    },

    fetchPage(url) {
      var self = this
      var settled = false

      if (typeof bridge === 'undefined' || !bridge.execShell) {
        self.errorMsg = 'bridge不可用。浏览器需要libjsapi_bridge.so支持，请在LoliCVi环境中运行，或将此页面添加到LoliCVi应用中。'
        self.mode = 'error'
        return
      }

      var cmd = 'curl -s -L --max-time 15 -k -A "Mozilla/5.0 (Linux; Android 10)" "' + url + '"'

      function onSuccess(output) {
        if (settled) return
        settled = true
        var text = String(output || '')
        if (text.length > 20) {
          self.pageContent = self.extractText(text)
          if (self.pageContent.length > 0) {
            self.mode = 'page'
          } else {
            self.errorMsg = '页面内容为空或无法解析'
            self.mode = 'error'
          }
        } else {
          self.errorMsg = '空响应或网络错误'
          self.mode = 'error'
        }
      }

      function onError(msg) {
        if (settled) return
        settled = true
        self.errorMsg = msg
        self.mode = 'error'
      }

      try {
        var ret = bridge.execShell(cmd, onSuccess)

        if (typeof ret === 'string' && ret.length > 0) {
          onSuccess(ret)
        } else if (ret && typeof ret === 'object' && ret.output) {
          onSuccess(ret.output)
        }

        setTimeout(function() {
          onError('请求超时（18秒），请检查网络连接')
        }, 18000)
      } catch (e) {
        try {
          var output = bridge.execShell(cmd)
          if (output && String(output).length > 20) {
            onSuccess(output)
          } else {
            onError('execShell返回空: ' + (e.message || String(e)))
          }
        } catch (e2) {
          onError('execShell错误: ' + (e2.message || String(e2)))
        }
      }
    },

    extractText(html) {
      if (!html) return ''
      var text = String(html)

      text = text.replace(/<script[\s\S]*?<\/script>/gi, '')
      text = text.replace(/<style[\s\S]*?<\/style>/gi, '')
      text = text.replace(/<!--[\s\S]*?-->/g, '')
      text = text.replace(/<noscript[\s\S]*?<\/noscript>/gi, '')

      text = text.replace(/<br\s*\/?>/gi, '\n')
      text = text.replace(/<\/p>/gi, '\n')
      text = text.replace(/<\/div>/gi, '\n')
      text = text.replace(/<\/li>/gi, '\n')
      text = text.replace(/<\/h[1-6]>/gi, '\n')
      text = text.replace(/<\/tr>/gi, '\n')

      text = text.replace(/<[^>]+>/g, '')

      text = text.replace(/&nbsp;/g, ' ')
      text = text.replace(/&lt;/g, '<')
      text = text.replace(/&gt;/g, '>')
      text = text.replace(/&amp;/g, '&')
      text = text.replace(/&quot;/g, '"')
      text = text.replace(/&#39;/g, "'")
      text = text.replace(/&hellip;/g, '...')
      text = text.replace(/&mdash;/g, '-')
      text = text.replace(/&ndash;/g, '-')
      text = text.replace(/&#(\d+);/g, function(m, code) {
        return String.fromCharCode(parseInt(code, 10))
      })

      text = text.replace(/[ \t]+/g, ' ')
      text = text.replace(/ \n/g, '\n')
      text = text.replace(/\n /g, '\n')
      text = text.replace(/\n{3,}/g, '\n\n')
      text = text.replace(/^\n+/, '')
      text = text.replace(/\n+$/, '')

      if (text.length > 5000) {
        text = text.substring(0, 5000) + '\n\n[内容已截断]'
      }

      return text
    }
  }
}
</script>

<style lang="less" scoped>
@import "base.less";

.browser {
  width: 100%;
  height: 100%;
  flex-direction: column;
  background-color: #0d1b2a;
}

/* ====== 顶部导航栏 ====== */
.topbar {
  flex-direction: row;
  height: 50px;
  background-color: #1b263b;
  border-bottom: 2px solid #415a77;
  align-items: center;
}

.nav-btn {
  width: 90px;
  height: 40px;
  background-color: #415a77;
  border-radius: 8px;
  align-items: center;
  justify-content: center;
  margin-left: 8px;
}

.nav-btn:active {
  background-color: #586d92;
}

.nav-btn-text {
  font-size: 18px;
  color: #e0e1dd;
  font-weight: 600;
}

.url-bar {
  flex: 1;
  height: 36px;
  background-color: #0d1b2a;
  border-radius: 8px;
  margin: 0 8px;
  padding: 0 12px;
  flex-direction: row;
  align-items: center;
}

.url-text {
  font-size: 16px;
  color: #778da3;
  flex: 1;
  lines: 1;
}

/* ====== 内容区域 ====== */
.content {
  flex: 1;
  background-color: #0d1b2a;
}

.section-header {
  height: 30px;
  background-color: #1b263b;
  padding: 0 16px;
  flex-direction: row;
  align-items: center;
}

.section-title {
  font-size: 18px;
  color: #e0e1dd;
  font-weight: 700;
}

/* ====== 书签列表 ====== */
.bookmark-scroll {
  flex: 1;
}

.bm-item {
  flex-direction: row;
  height: 42px;
  background-color: #1b263b;
  border-bottom: 1px solid #2a3a52;
  align-items: center;
}

.bm-item:active {
  background-color: #2a3a52;
}

.bm-label-box {
  width: 56px;
  height: 32px;
  background-color: #415a77;
  border-radius: 6px;
  margin-left: 12px;
  align-items: center;
  justify-content: center;
}

.bm-label {
  font-size: 16px;
  color: #e0e1dd;
  font-weight: 700;
}

.bm-info {
  flex: 1;
  margin-left: 12px;
  flex-direction: row;
  align-items: center;
}

.bm-name {
  font-size: 16px;
  color: #e0e1dd;
  font-weight: 600;
  width: 120px;
}

.bm-url {
  font-size: 13px;
  color: #778da3;
  flex: 1;
}

.footer-hint {
  height: 40px;
  align-items: center;
  justify-content: center;
}

.footer-text {
  font-size: 14px;
  color: #415a77;
}

/* ====== 加载中 ====== */
.loading-box {
  flex: 1;
  align-items: center;
  justify-content: center;
}

.loading-text {
  font-size: 24px;
  color: #e0e1dd;
  margin-bottom: 12px;
}

.loading-url {
  font-size: 14px;
  color: #778da3;
}

/* ====== 网页内容 ====== */
.page-scroll {
  flex: 1;
  padding: 12px 16px;
}

.page-content {
  font-size: 16px;
  color: #c9d1d9;
  line-height: 24px;
}

/* ====== 错误提示 ====== */
.error-box {
  flex: 1;
  align-items: center;
  justify-content: center;
  padding: 0 24px;
}

.error-title {
  font-size: 24px;
  color: #e94560;
  font-weight: 700;
  margin-bottom: 12px;
}

.error-url {
  font-size: 14px;
  color: #778da3;
  margin-bottom: 12px;
}

.error-detail {
  font-size: 14px;
  color: #a0a0a0;
  line-height: 20px;
  text-align: center;
  margin-bottom: 24px;
}

.retry-btn {
  width: 200px;
  height: 50px;
  background-color: #e94560;
  border-radius: 10px;
  align-items: center;
  justify-content: center;
}

.retry-btn:active {
  background-color: #c73851;
}

.retry-text {
  font-size: 20px;
  color: #ffffff;
  font-weight: 700;
}

/* ====== 底部快捷栏 ====== */
.bottombar {
  flex-direction: row;
  height: 40px;
  background-color: #1b263b;
  border-top: 2px solid #415a77;
  align-items: center;
  padding: 0 4px;
}

.quick-btn {
  flex: 1;
  height: 32px;
  background-color: #415a77;
  border-radius: 6px;
  margin: 0 4px;
  align-items: center;
  justify-content: center;
}

.quick-btn:active {
  background-color: #586d92;
}

.quick-text {
  font-size: 15px;
  color: #e0e1dd;
  font-weight: 600;
}
</style>
