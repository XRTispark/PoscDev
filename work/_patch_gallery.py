import io

p = r"E:\A CODING\LoliCVi\projects\randompic\pages\index\index.js"
raw = io.open(p, "rb").read()
crlf = b"\r\n" in raw
s = raw.decode("utf-8")


def cv(t):
    return t.replace("\n", "\r\n") if crlf else t


repls = []

# 1) data(): 去掉不再需要的 galleryTimer / galleryFallbackTried，更新注释
repls.append((r"""      // --- 相册 ---
      galleryShow: false,
      galleryList: [],        // [{name, path, size}]
      galleryIdx: 0,
      galleryBusy: false,
      galleryMsg: '',
      gallerySrc: '',         // file:// 或 data:image/...;base64,
      galleryKey: 0,          // 换图必须换 key
      galleryTimer: null,
      galleryFallbackTried: false,
      galleryLoadState: '',   // pending | ok
      galleryStage: 0,        // 0=file:// 1=base64:// 2=data: 3=放弃
      galleryB64: '',         // 缓存当前图的 base64，避免重复读
      galleryDelAsk: false,
""", r"""      // --- 相册 ---
      galleryShow: false,
      galleryList: [],        // [{name, path, size}]
      galleryIdx: 0,
      galleryBusy: false,
      galleryMsg: '',
      gallerySrc: '',         // file:// / base64:// / data:image/...;base64,
      galleryKey: 0,          // 换图必须换 key
      galleryLoadState: '',   // pending | ok
      galleryStage: 0,        // 0=file:// 1=base64:// 2=data:（手动轮换或 error 降级）
      galleryB64: '',         // 缓存当前图的 base64，避免重复读
      galleryDelAsk: false,
"""))

# 2) beforeDestroy: 去掉 galleryTimer 清理
repls.append((r"""    if (this.loadTimer) { clearTimeout(this.loadTimer); this.loadTimer = null; }
    if (this.galleryTimer) { clearTimeout(this.galleryTimer); this.galleryTimer = null; }
  },
""", r"""    if (this.loadTimer) { clearTimeout(this.loadTimer); this.loadTimer = null; }
  },
"""))

# 3) closeGallery: 去掉 galleryTimer 清理
repls.append((r"""    closeGallery: function () {
      if (this.galleryTimer) { clearTimeout(this.galleryTimer); this.galleryTimer = null; }
      this.galleryShow = false;
""", r"""    closeGallery: function () {
      this.galleryShow = false;
"""))

# 4a) showGalleryIdx: 去掉定时 arm / 死字段，默认 file://
repls.append((r"""    showGalleryIdx: function (i) {
      if (!this.galleryList.length) { this.gallerySrc = ''; return; }
      if (i < 0) i = this.galleryList.length - 1;
      if (i >= this.galleryList.length) i = 0;
      this.galleryIdx = i;
      this.galleryStage = 0;
      this.galleryB64 = '';
      this.galleryFallbackTried = false;
      this.galleryLoadState = 'pending';
      this.galleryMsg = '';
      // loli 约定：本地路径用 file:// 前缀（原子 7605：只支持 http(s)、file://、base64://）
      this.gallerySrc = 'file://' + this.galleryList[i].path;
      this.galleryKey++;
      this.armGalleryTimer();
      console.warn('[RP] gallery show #' + i + ' stage=0 ' + this.galleryList[i].path);
    },
""", r"""    showGalleryIdx: function (i) {
      if (!this.galleryList.length) { this.gallerySrc = ''; return; }
      if (i < 0) i = this.galleryList.length - 1;
      if (i >= this.galleryList.length) i = 0;
      this.galleryIdx = i;
      this.galleryB64 = '';
      this.galleryLoadState = 'pending';
      this.galleryMsg = '';
      // loli 约定：本地路径用 file:// 前缀（原子 7605：只支持 http(s)、file://、base64://）
      this.galleryStage = 0;
      this.gallerySrc = 'file://' + this.galleryList[i].path;
      this.galleryKey++;
      console.warn('[RP] gallery show #' + i + ' stage=0 ' + this.galleryList[i].path);
    },
"""))

# 4b) 用「仅 error 驱动降级」替换自动定时 armGalleryTimer，并加 scheme 名
repls.append((r"""    armGalleryTimer: function () {
      var self = this;
      if (this.galleryTimer) { clearTimeout(this.galleryTimer); this.galleryTimer = null; }
      // 设备 image 组件有可能既不 load 也不 error（历史远程图就出现过），
      // 8s 后进入下一级方案；但推进到最后一级就停住并保留 src，
      // 绝不把「可能已经正常显示」的图换成空文本。
      this.galleryTimer = setTimeout(function () {
        self.galleryTimer = null;
        if (!self.galleryShow || self.galleryLoadState === 'ok') return;
        if (self.galleryStage >= 2) {
          console.warn('[RP] gallery keep src at final stage=' + self.galleryStage);
          return;
        }
        self.galleryFallback();
      }, 8000);
    },

    onGalleryLoad: function () {
      console.warn('[RP] gallery loaded stage=' + this.galleryStage);
      this.galleryLoadState = 'ok';
      if (this.galleryTimer) { clearTimeout(this.galleryTimer); this.galleryTimer = null; }
    },

    onGalleryError: function () {
      console.warn('[RP] gallery error stage=' + this.galleryStage);
      if (this.galleryTimer) { clearTimeout(this.galleryTimer); this.galleryTimer = null; }
      if (this.galleryStage >= 2) { this.galleryMsg = '预览失败'; return; }
      this.galleryFallback();
    },
""", r"""    // 设备 image 组件的 load/error 事件历史上并不总是触发（远程图曾出现既不 load 也不 error）。
    // 所以不做定时自动换源 —— 那会把「可能已经正常显示」的 file:// 图换掉。
    // 只在收到明确 error 时自动降级一级；用户看不到图时点「换方式」手动轮换。
    onGalleryLoad: function () {
      console.warn('[RP] gallery loaded stage=' + this.galleryStage);
      this.galleryLoadState = 'ok';
    },

    onGalleryError: function () {
      console.warn('[RP] gallery error stage=' + this.galleryStage);
      if (this.galleryStage >= 2) { this.galleryMsg = '预览失败'; return; }
      this.galleryFallback();
    },

    gallerySchemeName: function () {
      return ['file', 'base64', 'data'][this.galleryStage] || 'file';
    },
"""))

# 4c) galleryFallback -> applyGalleryStage + galleryFallback + galleryCycleScheme
repls.append((r"""    // 按 loli 优先级递进：file:// -> base64:// -> data: -> 放弃。
    // 原子 7605 写的是 base64://，原子 6061 又有 data:image/jpeg;base64,，两种都试。
    galleryFallback: function () {
      var it = this.galleryList[this.galleryIdx];
      if (!it) return;
      if (this.galleryStage >= 3) { this.galleryMsg = '预览失败'; return; }

      var b64 = this.readGalleryB64(it);
      if (b64.length < 64) {
        this.galleryMsg = '预览失败（读不到图片数据）';
        console.warn('[RP] gallery fallback empty len=' + b64.length);
        return;
      }
      var ext = it.path.split('.').pop().toLowerCase();
      var mime = (ext === 'png') ? 'image/png' : (ext === 'webp' ? 'image/webp' : 'image/jpeg');

      this.galleryStage++;
      this.galleryLoadState = 'pending';
      if (this.galleryStage === 1) this.gallerySrc = 'base64://' + b64;
      else this.gallerySrc = 'data:' + mime + ';base64,' + b64;
      this.galleryKey++;
      console.warn('[RP] gallery stage=' + this.galleryStage + ' src=' + this.gallerySrc.slice(0, 24));
      this.armGalleryTimer();
    },
""", r"""    // 把当前图的显示方式设为指定级：0=file:// 1=base64:// 2=data:
    // 原子 7605 列 base64://，原子 6061 列 data:image/jpeg;base64,，file:// 首选。
    applyGalleryStage: function (stage) {
      var it = this.galleryList[this.galleryIdx];
      if (!it) return;
      this.galleryStage = stage;
      this.galleryLoadState = 'pending';
      this.galleryMsg = '';
      if (stage === 0) {
        this.gallerySrc = 'file://' + it.path;
      } else {
        var b64 = this.readGalleryB64(it);
        if (b64.length < 64) {
          this.galleryMsg = '预览失败（读不到图片数据）';
          console.warn('[RP] gallery b64 empty len=' + b64.length);
          return;
        }
        var ext = it.path.split('.').pop().toLowerCase();
        var mime = (ext === 'png') ? 'image/png' : (ext === 'webp' ? 'image/webp' : 'image/jpeg');
        if (stage === 1) this.gallerySrc = 'base64://' + b64;
        else this.gallerySrc = 'data:' + mime + ';base64,' + b64;
      }
      this.galleryKey++;
      console.warn('[RP] gallery stage=' + this.galleryStage + ' src=' + this.gallerySrc.slice(0, 24));
    },

    // error 事件触发的自动降级（只降一级；到最终级停住）
    galleryFallback: function () {
      if (this.galleryStage >= 2) { this.galleryMsg = '预览失败'; return; }
      this.applyGalleryStage(this.galleryStage + 1);
    },

    // 用户手动轮换：file:// -> base64:// -> data: -> file://
    galleryCycleScheme: function () {
      var next = this.galleryStage + 1;
      if (next > 2) next = 0;
      this.applyGalleryStage(next);
    },
"""))

# 5) render 顶栏：加「换方式」按钮（div 与其 text 都绑 click）
repls.append((r"""        [_vm._v('相册 · ' + _vm._s(gLen) + ' 张  /userdisk/Favorite/Pictures')]),
      _c('div', { staticClass: ['galleryBtn'],
                  on: { click: function () { _vm.scanGallery(); } } }, [
""", r"""        [_vm._v('相册 · ' + _vm._s(gLen) + ' 张  /userdisk/Favorite/Pictures')]),
      _c('div', { staticClass: ['galleryBtn'],
                  on: { click: function () { _vm.galleryCycleScheme(); } } }, [
        _c('text', { staticClass: ['galleryBtnText'],
                     on: { click: function () { _vm.galleryCycleScheme(); } } },
          [_vm._v('换方式·' + _vm._s(_vm.gallerySchemeName()))])
      ]),
      _c('div', { staticClass: ['galleryBtn'],
                  on: { click: function () { _vm.scanGallery(); } } }, [
"""))

# 6) render 底部信息：加自助提示
repls.append((r"""    var gInfoTxt = gCur
      ? '(' + _vm._s(_vm.galleryIdx + 1) + '/' + _vm._s(gLen) + ') ' +
        _vm._s(gCur.name) + '  ' + _vm._s(_vm.gallerySizeText(gCur.size))
      : (_vm.galleryMsg || '');
""", r"""    var gInfoTxt = gCur
      ? '(' + _vm._s(_vm.galleryIdx + 1) + '/' + _vm._s(gLen) + ') ' +
        _vm._s(gCur.name) + '  ' + _vm._s(_vm.gallerySizeText(gCur.size)) +
        '  · 看不到图请点「换方式」'
      : (_vm.galleryMsg || '');
"""))

for i, (old, new) in enumerate(repls):
    old = cv(old)
    new = cv(new)
    n = s.count(old)
    assert n == 1, "repl #%d: expected exactly 1 match, got %d for:\n%s" % (i, n, old[:120])
    s = s.replace(old, new, 1)

io.open(p, "wb").write(s.encode("utf-8"))
print("OK: applied %d replacements, crlf=%s, bytes=%d" % (len(repls), crlf, len(s.encode("utf-8"))))
