# -*- coding: utf-8 -*-
"""一次性补丁（静态构建用）：
1) 全屏放大上限 5x -> 8x
2) 相册图片 1-8x 放大：+/- 按钮、100% 点击复位、双指 pinch、单指平移
3) 相册底部选图栏 64px -> 40px（缩略格 50px -> 30px）
"""
import sys

P = r'E:\A CODING\LoliCVi\projects\randompic\pages\index\index.js'
raw = open(P, 'rb').read()
crlf = b'\r\n' in raw
txt = raw.decode('utf-8')
if crlf:
    txt = txt.replace('\r\n', '\n')

R = []
def add(old, new, label):
    R.append((old, new, label))

# ---- A1 全屏 clamp 上限 ----
add("""    clampFs: function () {
      if (this.fsScale < 1) this.fsScale = 1;
      if (this.fsScale > 5) this.fsScale = 5;
      this.fsCanIn = this.fsScale < 5;
      this.fsCanOut = this.fsScale > 1;
      this.updateFsText();
    },""",
"""    clampFs: function () {
      if (this.fsScale < 1) this.fsScale = 1;
      if (this.fsScale > 8) this.fsScale = 8;   // 放大上限 8x（原 5x）
      this.fsCanIn = this.fsScale < 8;
      this.fsCanOut = this.fsScale > 1;
      this.updateFsText();
    },""", 'A1 clampFs 5->8')

# ---- A2 全屏 zoomIn 上限 ----
add("""    zoomIn: function () { this.animateFs(Math.min(5, this.fsScale + 0.5)); },
    zoomOut: function () { this.animateFs(Math.max(1, this.fsScale - 0.5)); },""",
"""    zoomIn: function () { this.animateFs(Math.min(8, this.fsScale + 0.5)); },
    zoomOut: function () { this.animateFs(Math.max(1, this.fsScale - 0.5)); },""",
'A2 zoomIn 5->8')

# ---- B1 data 新增相册缩放/平移字段 ----
add("""      galleryB64: '',         // 缓存当前图的 base64，避免重复读
      galleryDelAsk: false,""",
"""      galleryB64: '',         // 缓存当前图的 base64，避免重复读
      galleryDelAsk: false,
      galleryZoom: 1,         // 相册图片放大 1-8x
      galleryX: 0,            // 放大后平移
      galleryY: 0,
      galleryDrag: null,""", 'B1 data fields')

# ---- B2 换图回到 1:1 ----
add("""      this.galleryIdx = i;
      this.galleryB64 = '';
      this.galleryLoadState = 'pending';""",
"""      this.galleryIdx = i;
      this.galleryB64 = '';
      this.galleryZoom = 1;   // 换图回到 1:1
      this.galleryX = 0;
      this.galleryY = 0;
      this.galleryDrag = null;
      this.galleryLoadState = 'pending';""", 'B2 showGalleryIdx reset')

# ---- B3 新增相册缩放/平移方法 ----
add("""    // 用户手动轮换：file:// -> base64:// -> data: -> file://
    galleryCycleScheme: function () {
      var next = this.galleryStage + 1;
      if (next > 2) next = 0;
      this.applyGalleryStage(next);
    },

    galleryStep: function (d) {""",
"""    // 用户手动轮换：file:// -> base64:// -> data: -> file://
    galleryCycleScheme: function () {
      var next = this.galleryStage + 1;
      if (next > 2) next = 0;
      this.applyGalleryStage(next);
    },

    // ============ 相册图片放大（1-8x）============
    // scale/translate 作用在包裹 image 的容器 div 上（与全屏 fsCanvas 同款 transform），
    // 不依赖 image 组件自身是否响应 src/style 变化。
    galleryClampZoom: function () {
      if (this.galleryZoom < 1) this.galleryZoom = 1;
      if (this.galleryZoom > 8) this.galleryZoom = 8;
      this.galleryZoom = Math.round(this.galleryZoom * 10) / 10;
    },
    galleryZoomIn: function () {
      this.galleryZoom = Math.min(8, this.galleryZoom + 0.5);
      this.galleryClampZoom();
      console.warn('[RP] gallery zoom+ =' + this.galleryZoom);
    },
    galleryZoomOut: function () {
      this.galleryZoom = Math.max(1, this.galleryZoom - 0.5);
      this.galleryClampZoom();
      console.warn('[RP] gallery zoom- =' + this.galleryZoom);
    },
    galleryZoomReset: function () {
      this.galleryZoom = 1;
      this.galleryX = 0;
      this.galleryY = 0;
      this.galleryDrag = null;
      this.galleryClampZoom();
      console.warn('[RP] gallery zoom reset');
    },

    onGalleryTouchStart: function (e) {
      var ts = e.changedTouches || e.touches || [];
      if (ts.length >= 2) {
        var dx = ts[0].pageX - ts[1].pageX;
        var dy = ts[0].pageY - ts[1].pageY;
        this.galleryDrag = { dist: Math.sqrt(dx * dx + dy * dy), scale: this.galleryZoom };
      } else if (ts.length === 1) {
        this.galleryDrag = { x: ts[0].pageX, y: ts[0].pageY,
                             sx: this.galleryX, sy: this.galleryY };
      }
    },

    onGalleryTouchMove: function (e) {
      if (!this.galleryDrag) return;
      var ts = e.changedTouches || e.touches || [];
      if (ts.length >= 2 && this.galleryDrag.dist) {
        var dx = ts[0].pageX - ts[1].pageX;
        var dy = ts[0].pageY - ts[1].pageY;
        var d = Math.sqrt(dx * dx + dy * dy);
        this.galleryZoom = this.galleryDrag.scale * (d / this.galleryDrag.dist);
        this.galleryClampZoom();
      } else if (ts.length === 1 && this.galleryDrag.sx !== undefined) {
        this.galleryX = this.galleryDrag.sx + (ts[0].pageX - this.galleryDrag.x);
        this.galleryY = this.galleryDrag.sy + (ts[0].pageY - this.galleryDrag.y);
      }
    },

    onGalleryTouchEnd: function () {
      this.galleryDrag = null;
    },

    galleryStep: function (d) {""", 'B3 zoom/pan methods')

# ---- B4 样式：压低选图栏 + 新增缩放控件样式 ----
add("""  galleryThumbs: { height: '64px', display: 'flex', flexDirection: 'row',
                   alignItems: 'center', paddingLeft: '10px', paddingRight: '10px',
                   backgroundColor: 'rgba(0,0,0,0.45)' },
  galleryThumb: { width: '56px', height: '50px', borderRadius: '4px',
                  marginRight: '8px', backgroundColor: '#444',
                  display: 'flex', alignItems: 'center', justifyContent: 'center' },
  galleryThumbOn: { backgroundColor: '#41b883' },
  galleryThumbText: { fontSize: '12px', color: '#ffffff' },""",
"""  // 选图栏压低：64px -> 40px，缩略格 50px -> 30px，给上方图片区让出高度
  galleryThumbs: { height: '40px', display: 'flex', flexDirection: 'row',
                   alignItems: 'center', paddingLeft: '10px', paddingRight: '10px',
                   backgroundColor: 'rgba(0,0,0,0.45)' },
  galleryThumb: { width: '48px', height: '30px', borderRadius: '3px',
                  marginRight: '6px', backgroundColor: '#444',
                  display: 'flex', alignItems: 'center', justifyContent: 'center' },
  galleryThumbOn: { backgroundColor: '#41b883' },
  galleryThumbText: { fontSize: '11px', color: '#ffffff' },
  galleryCanvas: { width: '100%', height: '100%',
                   display: 'flex', alignItems: 'center', justifyContent: 'center' },
  galleryZoomBtn: { width: '44px', height: '36px', backgroundColor: '#3a4a5a',
                    borderRadius: '4px', marginRight: '6px',
                    display: 'flex', alignItems: 'center', justifyContent: 'center' },
  galleryZoomLabel: { width: '68px', height: '36px', marginRight: '6px',
                      display: 'flex', alignItems: 'center', justifyContent: 'center' },
  galleryZoomLabelText: { fontSize: '14px', color: '#ffffff' },""",
'B4 styles')

# ---- B5 render: gStage 包一层可缩放 canvas，绑 touch ----
add("""    var gStage = _c('div', { staticClass: ['galleryStage'] }, [gStageChild]);""",
"""    var gZoomStyle = 'transform: translate(' + Math.round(_vm.galleryX) + 'px, ' +
      Math.round(_vm.galleryY) + 'px) scale(' + _vm.galleryZoom + '); ' +
      'transform-origin: center center;';
    var gCanvas = _c('div', { staticClass: ['galleryCanvas'], style: gZoomStyle }, [gStageChild]);
    var gStage = _c('div', {
      staticClass: ['galleryStage'],
      on: {
        touchstart: function (e) { _vm.onGalleryTouchStart(e); },
        touchmove: function (e) { _vm.onGalleryTouchMove(e); },
        touchend: function (e) { _vm.onGalleryTouchEnd(e); }
      }
    }, [gCanvas]);""", 'B5 gStage canvas+touch')

# ---- B6 render: gFoot 加缩放控件 ----
add("""    var gFoot = _c('div', { staticClass: ['galleryFoot'] }, [
      _c('text', { staticClass: ['galleryInfo'] }, [_vm._v(gInfoTxt)]),
      _c('div', { staticClass: ['galleryNav'],
                  on: { click: function () { _vm.galleryStep(-1); } } }, [
        _c('text', { staticClass: ['galleryNavText'],
                     on: { click: function () { _vm.galleryStep(-1); } } }, [_vm._v('‹')])
      ]),
      _c('div', { staticClass: ['galleryNav'],
                  on: { click: function () { _vm.galleryStep(1); } } }, [
        _c('text', { staticClass: ['galleryNavText'],
                     on: { click: function () { _vm.galleryStep(1); } } }, [_vm._v('›')])
      ])
    ]);""",
"""    var gZoomTxt = Math.round(_vm.galleryZoom * 100) + '%';
    var gFoot = _c('div', { staticClass: ['galleryFoot'] }, [
      _c('div', { staticClass: ['galleryZoomBtn'],
                  on: { click: function () { _vm.galleryZoomOut(); } } }, [
        _c('text', { staticClass: ['galleryNavText'],
                     on: { click: function () { _vm.galleryZoomOut(); } } }, [_vm._v('-')])
      ]),
      _c('div', { staticClass: ['galleryZoomLabel'],
                  on: { click: function () { _vm.galleryZoomReset(); } } }, [
        _c('text', { staticClass: ['galleryZoomLabelText'],
                     on: { click: function () { _vm.galleryZoomReset(); } } },
          [_vm._v(gZoomTxt)])
      ]),
      _c('div', { staticClass: ['galleryZoomBtn'],
                  on: { click: function () { _vm.galleryZoomIn(); } } }, [
        _c('text', { staticClass: ['galleryNavText'],
                     on: { click: function () { _vm.galleryZoomIn(); } } }, [_vm._v('+')])
      ]),
      _c('text', { staticClass: ['galleryInfo'] }, [_vm._v(gInfoTxt)]),
      _c('div', { staticClass: ['galleryNav'],
                  on: { click: function () { _vm.galleryStep(-1); } } }, [
        _c('text', { staticClass: ['galleryNavText'],
                     on: { click: function () { _vm.galleryStep(-1); } } }, [_vm._v('‹')])
      ]),
      _c('div', { staticClass: ['galleryNav'],
                  on: { click: function () { _vm.galleryStep(1); } } }, [
        _c('text', { staticClass: ['galleryNavText'],
                     on: { click: function () { _vm.galleryStep(1); } } }, [_vm._v('›')])
      ])
    ]);""", 'B6 gFoot zoom controls')

# ---- B7 info 提示 ----
add("""        '  · 看不到图请点「换方式」'""",
"""        '  · ±/双指 1-8× · 看不到图点「换方式」'""", 'B7 info hint')

for old, new, label in R:
    c = txt.count(old)
    if c != 1:
        print('FAIL %s count=%d' % (label, c))
        sys.exit(1)
    txt = txt.replace(old, new, 1)
    print('ok %s' % label)

out = txt.replace('\n', '\r\n') if crlf else txt
open(P, 'wb').write(out.encode('utf-8'))
print('OK: applied %d replacements, crlf=%s, bytes=%d' %
      (len(R), crlf, len(out.encode('utf-8'))))
