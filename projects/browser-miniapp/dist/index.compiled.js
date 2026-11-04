
var __indexComponent = {
  _compiled: true,
  _scopeId: 'data-v-93509772',
  staticRenderFns: [],
  render: function() {
    with(this){return _c('div',{staticClass:"browser"},[_c('div',{staticClass:"topbar"},[_c('div',{staticClass:"nav-btn",on:{"click":goHome}},[_c('text',{staticClass:"nav-btn-text",on:{"click":goHome}},[_v("主页")])]),_v(" "),_c('div',{staticClass:"url-bar"},[_c('text',{staticClass:"url-text"},[_v(_s(displayUrl))])]),_v(" "),_c('div',{staticClass:"nav-btn",on:{"click":reload}},[_c('text',{staticClass:"nav-btn-text",on:{"click":reload}},[_v("刷新")])])]),_v(" "),(mode === 'home')?_c('div',{staticClass:"content"},[_c('div',{staticClass:"section-header"},[_c('text',{staticClass:"section-title"},[_v("书签")])]),_v(" "),_c('div',{staticClass:"bookmark-scroll"},[_l((bookmarks),function(bm){return _c('div',{key:bm.url,staticClass:"bm-item",on:{"click":function($event){return visit(bm)}}},[_c('div',{staticClass:"bm-label-box",on:{"click":function($event){return visit(bm)}}},[_c('text',{staticClass:"bm-label",on:{"click":function($event){return visit(bm)}}},[_v(_s(bm.label))])]),_v(" "),_c('div',{staticClass:"bm-info",on:{"click":function($event){return visit(bm)}}},[_c('text',{staticClass:"bm-name",on:{"click":function($event){return visit(bm)}}},[_v(_s(bm.name))]),_v(" "),_c('text',{staticClass:"bm-url",on:{"click":function($event){return visit(bm)}}},[_v(_s(bm.url))])])])}),_v(" "),_c('div',{staticClass:"footer-hint"},[_c('text',{staticClass:"footer-text"},[_v("点击书签访问网页")])])],2)]):_e(),_v(" "),(mode === 'loading')?_c('div',{staticClass:"content"},[_c('div',{staticClass:"loading-box"},[_c('text',{staticClass:"loading-text"},[_v("加载中...")]),_v(" "),_c('text',{staticClass:"loading-url"},[_v(_s(currentUrl))])])]):_e(),_v(" "),(mode === 'page')?_c('div',{staticClass:"content"},[_c('div',{staticClass:"page-scroll"},[_c('text',{staticClass:"page-content"},[_v(_s(pageContent))])])]):_e(),_v(" "),(mode === 'error')?_c('div',{staticClass:"content"},[_c('div',{staticClass:"error-box"},[_c('text',{staticClass:"error-title"},[_v("加载失败")]),_v(" "),_c('text',{staticClass:"error-url"},[_v(_s(currentUrl))]),_v(" "),_c('text',{staticClass:"error-detail"},[_v(_s(errorMsg))]),_v(" "),_c('div',{staticClass:"retry-btn",on:{"click":reload}},[_c('text',{staticClass:"retry-text",on:{"click":reload}},[_v("重试")])])])]):_e(),_v(" "),_c('div',{staticClass:"bottombar"},_l((quickLinks),function(bm){return _c('div',{key:bm.url,staticClass:"quick-btn",on:{"click":function($event){return visitQuick(bm)}}},[_c('text',{staticClass:"quick-text",on:{"click":function($event){return visitQuick(bm)}}},[_v(_s(bm.label))])])}),0)])}
  },
  name: 'index',
  data: function() {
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
    displayUrl: function() {
      if (this.mode === 'home') return '浏览器主页'
      if (this.mode === 'loading') return '加载中...'
      return this.currentUrl
    }
  },

  methods: {
    goHome: function() {
      this.mode = 'home'
      this.currentUrl = ''
      this.pageContent = ''
      this.errorMsg = ''
    },

    visit: function(bm) {
      this.currentUrl = bm.url
      this.mode = 'loading'
      this.pageContent = ''
      this.errorMsg = ''
      this.fetchPage(bm.url)
    },

    visitQuick: function(bm) {
      this.currentUrl = bm.url
      this.mode = 'loading'
      this.pageContent = ''
      this.errorMsg = ''
      this.fetchPage(bm.url)
    },

    reload: function() {
      if (this.currentUrl) {
        this.mode = 'loading'
        this.pageContent = ''
        this.errorMsg = ''
        this.fetchPage(this.currentUrl)
      }
    },

    fetchPage: function(url) {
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

    extractText: function(html) {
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
};
