var render = function () {
  var _vm = this;
  var _h = _vm.$createElement;
  var _c = _vm._self._c || _h;

  // ---- 顶栏：标题 + 说明 + 换一张（2.15.6 顶栏） ----
  var topTitle = _c('text', { staticClass: ['title'] }, [
    _vm._v('随机图 · ' + _vm._s(_vm.curSource.name))
  ]);
  var topHelp = _c('div', {
    staticClass: ['topbarBtn'],
    on: { click: function () { _vm.showHelp(); } }
  }, [
    _c('text', { staticClass: ['topbarBtnText'],
                 on: { click: function () { _vm.showHelp(); } } }, [_vm._v('说明')])
  ]);
  var topFetch = _c('div', {
    staticClass: ['topbarBtn', 'topbarBtnOn'],
    on: { click: function () { _vm.fetchImage(); } }
  }, [
    _c('text', { staticClass: ['topbarBtnTextOn'],
                 on: { click: function () { _vm.fetchImage(); } } },
      [_vm._v(_vm.busy ? '获取中…' : '换一张')])
  ]);
  var topbar = _c('div', { staticClass: ['topbar'] }, [topTitle, topHelp, topFetch]);

  // ---- 图源标签 ----
  var tabs = [];
  for (var i = 0; i < _vm.sources.length; i++) {
    (function (idx) {
      var on = idx === _vm.curIdx;
      tabs.push(_c('div', {
        staticClass: on ? ['tab', 'tabOn'] : ['tab', 'tabOff'],
        on: { click: function () { _vm.switchSource(idx); } }
      }, [
        _c('text', {
          staticClass: on ? ['tabText', 'tabTextOn'] : ['tabText', 'tabTextOff'],
          on: { click: function () { _vm.switchSource(idx); } }
        }, [_vm._v(_vm.sources[idx].name)])
      ]));
    })(i);
  }
  var tabsRow = _c('div', { staticClass: ['tabs'] }, tabs);

  // ---- 左侧图片区 ----
  var imgBoxChildren = [];
  if (_vm.imgUrl) {
    imgBoxChildren.push(_c('image', {
      key: 'img_' + _vm.imgKey,
      staticClass: ['fullscreenImg'],
      attrs: { src: _vm.imgUrl, resize: 'contain' },
      on: {
        load: function () { _vm.onImgLoad(); },
        error: function () { _vm.onImgError('load'); }
      }
    }));
  } else if (_vm.loading) {
    imgBoxChildren.push(_c('text', { staticClass: ['loadingText'] },
      [_vm._v('加载中…')]));
  } else {
    imgBoxChildren.push(_c('text', { staticClass: ['imgPlaceholder'] },
      [_vm._v(_vm.imgHint)]));
  }
  if (_vm.waiting) {
    imgBoxChildren.push(_c('div', { staticClass: ['waitWrap'] }, [
      _c('text', { staticClass: ['waitText'] }, [_vm._v(_vm.waitText)])
    ]));
  }

  var imgBox = _c('div', {
    staticClass: ['imgBox'],
    on: { click: function () { _vm.openFullscreen(); } }
  }, imgBoxChildren);

  var metaLeft = _c('text', { staticClass: ['metaStatus'] }, [
    _vm._v(_vm.loading ? '加载中…' : (_vm.imgUrl ? '点击图片全屏查看' : '暂无图片'))
  ]);
  var metaRight = _vm.imgMeta
    ? _c('text', { staticClass: ['metaText'] }, [_vm._v(_vm.imgMeta)])
    : _vm._e();
  var metaRow = _c('div', { staticClass: ['metaRow'] }, [metaLeft, metaRight]);

  var left = _c('div', { staticClass: ['left'] }, [imgBox, metaRow]);

  // ---- 右侧参数面板 ----
  var rightChildren = [];
  rightChildren.push(_c('div', { staticClass: ['settingsHead'] }, [
    _c('text', { staticClass: ['settingsTitle'] }, [_vm._v('图片参数')])
  ]));

  var opts = (_vm.curSource.options || []);
  for (var oi = 0; oi < opts.length; oi++) {
    (function (opt) {
      var ctl;
      if (opt.type === 'select') {
        var items = [];
        for (var ii = 0; ii < opt.items.length; ii++) {
          (function (it) {
            var on = ('' + _vm.curCfg[opt.key]) === ('' + it.value);
            items.push(_c('div', {
              staticClass: on ? ['opt', 'optOn'] : ['opt', 'optOff'],
              on: { click: function () { _vm.pickOption(opt.key, it.value); } }
            }, [
              _c('text', {
                staticClass: on ? ['optText', 'optTextOn'] : ['optText', 'optTextOff'],
                on: { click: function () { _vm.pickOption(opt.key, it.value); } }
              }, [_vm._v(it.label)])
            ]));
          })(opt.items[ii]);
        }
        ctl = _c('div', { staticClass: ['selectBox'] }, items);
      } else {
        ctl = _c('div', {
          staticClass: ['inputBox'],
          on: { click: function () { _vm.editField(opt.key); } }
        }, [
          _c('text', { staticClass: ['inputValue'] },
            [_vm._v(_vm.curCfg[opt.key] || opt.placeholder || '')])
        ]);
      }
      rightChildren.push(_c('div', { staticClass: ['fieldRow'] }, [
        _c('text', { staticClass: ['fieldLabel'] }, [_vm._v(opt.label)]),
        ctl
      ]));
    })(opts[oi]);
  }

  var actionBtns = [
    _c('div', { staticClass: ['btn', 'btnPrimary'],
                on: { click: function () { _vm.fetchImage(); } } }, [
      _c('text', { staticClass: ['btnPrimaryText'],
                   on: { click: function () { _vm.fetchImage(); } } },
        [_vm._v('获取图片')])
    ]),
    _c('div', { staticClass: ['btn', 'btnSub'],
                on: { click: function () { _vm.download(); } } }, [
      _c('text', { staticClass: ['btnText'],
                   on: { click: function () { _vm.download(); } } },
        [_vm._v('保存')])
    ]),
    _c('div', { staticClass: ['btn', 'btnSub'],
                on: { click: function () { _vm.toggleSaveDir(); } } }, [
      _c('text', { staticClass: ['btnText'],
                   on: { click: function () { _vm.toggleSaveDir(); } } },
        [_vm._v('相册')])
    ])
  ];
  // 自定义源：网页里解析出多张时，提供「换一张」
  if (_vm.curSource.id === 'custom' && _vm.customCands.length > 1) {
    actionBtns.push(_c('div', { staticClass: ['btn', 'btnSub'],
                on: { click: function () { _vm.customNext(); } } }, [
      _c('text', { staticClass: ['btnText'],
                   on: { click: function () { _vm.customNext(); } } },
        [_vm._v('下一张')])
    ]));
  }
  var actions = _c('div', { staticClass: ['actions'] }, actionBtns);
  rightChildren.push(actions);

  var right = _c('div', { staticClass: ['right'] }, rightChildren);

  var body = _c('div', { staticClass: ['body'] }, [left, right]);

  var children = [topbar, tabsRow, body];

  // ---- 帮助 ----
  if (_vm.helpShow) {
    var lines = [];
    for (var li = 0; li < _vm.helpLines.length; li++) {
      lines.push(_c('text', { staticClass: ['helpLine'] }, [_vm._v(_vm.helpLines[li])]));
    }
    children.push(_c('div', { staticClass: ['helpModal'],
                              on: { click: function () { _vm.closeHelp(); } } }, [
      _c('div', { staticClass: ['helpPanel'] }, [
        _c('text', { staticClass: ['helpTitle'] }, [_vm._v('随机图 · 说明')]),
        _c('div', { staticClass: ['helpBody'] }, lines),
        _c('div', { staticClass: ['helpClose'],
                    on: { click: function () { _vm.closeHelp(); } } }, [
          _c('text', { staticClass: ['helpCloseText'],
                       on: { click: function () { _vm.closeHelp(); } } },
            [_vm._v('知道了')])
        ])
      ])
    ]));
  }

  // ---- 保存询问 ----
  if (_vm.saveAsk) {
    children.push(_c('div', { staticClass: ['askModal'] }, [
      _c('div', { staticClass: ['askPanel'] }, [
        _c('text', { staticClass: ['askTitle'] }, [
          _vm._v('保存到 ' + _vm._s(_vm.saveDir))
        ]),
        _c('div', { staticClass: ['askRow'] }, [
          _c('div', { staticClass: ['askBtn', 'askMain'],
                      on: { click: function () { _vm.saveAskNow(); } } }, [
            _c('text', { staticClass: ['askText'],
                         on: { click: function () { _vm.saveAskNow(); } } },
              [_vm._v('立即保存')])
          ]),
          _c('div', { staticClass: ['askBtn', 'askWait'],
                      on: { click: function () { _vm.saveAskWait(); } } }, [
            _c('text', { staticClass: ['askText'],
                         on: { click: function () { _vm.saveAskWait(); } } },
              [_vm._v('等大图')])
          ]),
          _c('div', { staticClass: ['askBtn', 'askCancel'],
                      on: { click: function () { _vm.saveAskCancel(); } } }, [
            _c('text', { staticClass: ['askText'],
                         on: { click: function () { _vm.saveAskCancel(); } } },
              [_vm._v('取消')])
          ])
        ])
      ])
    ]));
  }

  // ---- 搜索结果墙（多图选择）----
  if (_vm.searchShow) {
    var sTiles = [];
    var sr = _vm.searchResults || [];
    var pickMode = !!_vm.searchPick;
    for (var si = 0; si < sr.length; si++) {
      (function (ix) {
        var on = !!_vm.searchSel[ix];
        var it = sr[ix];
        // 图与数字都用同一个 handler，谁先收到点击都能生效；
        // toggleSearchSel 用「翻转」语义，重复触发等于取消，所以只在多选模式挂它。
        sTiles.push(_c('div', {
          staticClass: on ? ['sTile', 'sTileOn'] : ['sTile', 'sTile'],
          on: {
            click: function () {
              if (_vm.searchPick) _vm.toggleSearchSel(ix);
              else _vm.showSearchItem(ix);
            }
          }
        }, [
          _c('image', {
            key: 's_img_' + ix,
            staticClass: ['sTileImg'],
            attrs: { src: it.thumb || it.full, resize: 'contain' }
          }),
          _c('text', { staticClass: ['sTileNo'] },
            [_vm._v((on ? '✓ ' : '') + (ix + 1))])
        ]));
      })(si);
    }
    var sCount = _vm.searchSelCount();
    children.push(_c('div', { staticClass: ['searchModal'] }, [
      _c('div', { staticClass: ['searchBar'] }, [
        _c('text', { staticClass: ['searchTitle'] },
          [_vm._v('搜索结果 · ' + _vm._s(sr.length) + ' 张' +
                  (sCount ? ' · 已选 ' + _vm._s(sCount) : ''))]),
        _c('div', {
          staticClass: pickMode ? ['topbarBtn', 'topbarBtnOn'] : ['topbarBtn'],
          on: { click: function () { _vm.searchPickMode(); } }
        }, [
          _c('text', { staticClass: pickMode ? ['topbarBtnTextOn'] : ['topbarBtnText'],
                       on: { click: function () { _vm.searchPickMode(); } } },
            [_vm._v(pickMode ? '多选中' : '多选')])
        ]),
        _c('div', { staticClass: ['topbarBtn'],
                    on: { click: function () { _vm.clearSearchSel(); } } }, [
          _c('text', { staticClass: ['topbarBtnText'],
                       on: { click: function () { _vm.clearSearchSel(); } } }, [_vm._v('清空')])
        ]),
        _c('div', { staticClass: ['topbarBtn'],
                    on: { click: function () { _vm.saveSearchSelected(); } } }, [
          _c('text', { staticClass: ['topbarBtnText'],
                       on: { click: function () { _vm.saveSearchSelected(); } } },
            [_vm._v(_vm.searchSaveBusy ? '保存中…' : '保存所选')])
        ]),
        _c('div', { staticClass: ['topbarBtn'],
                    on: { click: function () { _vm.closeSearch(); } } }, [
          _c('text', { staticClass: ['topbarBtnText'],
                       on: { click: function () { _vm.closeSearch(); } } }, [_vm._v('关闭')])
        ])
      ]),
      _c('text', { staticClass: ['searchTip'] },
        [_vm._v(pickMode
          ? '多选模式：点图勾选/取消，再「保存所选」批量落盘'
          : '浏览模式：点图直接看大图；点顶部「多选」可勾选批量保存'
          )]),
      _c('div', { staticClass: ['searchGrid'] }, sTiles)
    ]));
  }

  // ---- 全屏 ----
  if (_vm.fullscreen) {
    children.push(_c('div', { staticClass: ['fullscreenLayer'] }, [
      _c('div', { staticClass: ['fsBar'] }, [
        _c('text', { staticClass: ['fsZoomText'] }, [_vm._v(_vm.fsZoomText)]),
        _c('text', { staticClass: ['fsStatusText'] },
          [_vm._v(_vm.imgMeta || '双指缩放 · 拖动查看')]),
        _c('div', { staticClass: ['fsBtns'] }, [
          _c('div', { staticClass: ['fsBtn', 'fsBtnOn'],
                      on: { click: function () { _vm.zoomIn(); } } }, [
            _c('text', { staticClass: ['fsBtnText'],
                         on: { click: function () { _vm.zoomIn(); } } }, [_vm._v('+')])
          ]),
          _c('div', { staticClass: ['fsBtn', 'fsBtnOn'],
                      on: { click: function () { _vm.zoomOut(); } } }, [
            _c('text', { staticClass: ['fsBtnText'],
                         on: { click: function () { _vm.zoomOut(); } } }, [_vm._v('-')])
          ]),
          _c('div', { staticClass: ['fsBtn', 'fsBtnReset'],
                      on: { click: function () { _vm.zoomReset(); } } }, [
            _c('text', { staticClass: ['fsBtnText'],
                         on: { click: function () { _vm.zoomReset(); } } }, [_vm._v('1:1')])
          ]),
          _c('div', { staticClass: ['fsBtn', 'fsBtnSave'],
                      on: { click: function () { _vm.download(); } } }, [
            _c('text', { staticClass: ['fsBtnSaveText'],
                         on: { click: function () { _vm.download(); } } }, [_vm._v('保存')])
          ]),
          _c('div', { staticClass: ['fsBtn', 'fsBtnClose'],
                      on: { click: function () { _vm.closeFullscreen(); } } }, [
            _c('text', { staticClass: ['fsBtnText'],
                         on: { click: function () { _vm.closeFullscreen(); } } }, [_vm._v('×')])
          ])
        ])
      ]),
      _c('div', {
        staticClass: ['fsStage'],
        on: {
          click: function () { _vm.onFsStageClick(); },
          touchstart: function (e) { _vm.onFsTouchStart(e); },
          touchmove: function (e) { _vm.onFsTouchMove(e); },
          touchend: function (e) { _vm.onFsTouchEnd(e); }
        }
      }, [
        _c('div', { staticClass: ['fsCanvas'], style: _vm.fsCanvasStyle }, [
          _vm.imgUrl ? _c('image', {
            key: 'fs_img_' + _vm.imgKey,
            staticClass: ['fullscreenImg'],
            attrs: { src: _vm.imgUrl, resize: 'contain' }
          }) : _vm._e()
        ])
      ])
    ]));
  }

  // ---- 相册 ----
  if (_vm.galleryShow) {
    var gList = _vm.galleryList || [];
    var gLen = gList.length;
    var gCur = gList[_vm.galleryIdx] || null;

    var gBar = _c('div', { staticClass: ['galleryBar'] }, [
      _c('text', { staticClass: ['galleryTitle'] },
        [_vm._v('相册 · ' + _vm._s(gLen) + ' 张  /userdisk/Favorite/Pictures')]),
      _c('div', { staticClass: ['galleryBtn'],
                  on: { click: function () { _vm.galleryCycleScheme(); } } }, [
        _c('text', { staticClass: ['galleryBtnText'],
                     on: { click: function () { _vm.galleryCycleScheme(); } } },
          [_vm._v('换方式·' + _vm._s(_vm.gallerySchemeName()))])
      ]),
      _c('div', { staticClass: ['galleryBtn'],
                  on: { click: function () { _vm.scanGallery(); } } }, [
        _c('text', { staticClass: ['galleryBtnText'],
                     on: { click: function () { _vm.scanGallery(); } } }, [_vm._v('刷新')])
      ]),
      _c('div', { staticClass: ['galleryBtn', 'galleryBtnDanger'],
                  on: { click: function () { _vm.galleryDelete(); } } }, [
        _c('text', { staticClass: ['galleryBtnText'],
                     on: { click: function () { _vm.galleryDelete(); } } }, [_vm._v('删除')])
      ]),
      _c('div', { staticClass: ['galleryBtn'],
                  on: { click: function () { _vm.closeGallery(); } } }, [
        _c('text', { staticClass: ['galleryBtnText'],
                     on: { click: function () { _vm.closeGallery(); } } }, [_vm._v('关闭')])
      ])
    ]);

    var gStageChild;
    if (_vm.gallerySrc) {
      gStageChild = _c('image', {
        key: 'g_img_' + _vm.galleryKey,
        staticClass: ['galleryImg'],
        attrs: { src: _vm.gallerySrc, resize: 'contain' },
        on: {
          load: function () { _vm.onGalleryLoad(); },
          error: function () { _vm.onGalleryError(); }
        }
      });
    } else {
      gStageChild = _c('text', { staticClass: ['galleryMsg'] },
        [_vm._v(_vm.galleryMsg || '相册为空，先保存一张图片吧')]);
    }
    var gZoomStyle = 'transform: translate(' + Math.round(_vm.galleryX) + 'px, ' +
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
    }, [gCanvas]);

    var gInfoTxt = gCur
      ? '(' + _vm._s(_vm.galleryIdx + 1) + '/' + _vm._s(gLen) + ') ' +
        _vm._s(gCur.name) + '  ' + _vm._s(_vm.gallerySizeText(gCur.size)) +
        '  · ±/双指 1-8× · 看不到图点「换方式」'
      : (_vm.galleryMsg || '');
    var gZoomTxt = Math.round(_vm.galleryZoom * 100) + '%';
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
    ]);

    // 缩略导航：只渲染当前附近的编号，避免长列表铺满
    var thumbs = [];
    if (gLen > 1) {
      var start = _vm.galleryIdx - 6;
      if (start < 0) start = 0;
      var end = start + 14;
      if (end > gLen) { end = gLen; start = end - 14; if (start < 0) start = 0; }
      for (var ti = start; ti < end; ti++) {
        (function (ix) {
          var on = ix === _vm.galleryIdx;
          thumbs.push(_c('div', {
            staticClass: on ? ['galleryThumb', 'galleryThumbOn'] : ['galleryThumb'],
            on: { click: function () { _vm.galleryPick(ix); } }
          }, [
            _c('text', { staticClass: ['galleryThumbText'],
                         on: { click: function () { _vm.galleryPick(ix); } } },
              [_vm._v('' + (ix + 1))])
          ]));
        })(ti);
      }
    }
    var gThumbs = _c('div', { staticClass: ['galleryThumbs'] }, thumbs);

    var gModalChildren = [gBar, gStage, gFoot, gThumbs];

    // 删除确认浮层
    if (_vm.galleryDelAsk && gCur) {
      gModalChildren.push(_c('div', { staticClass: ['galleryDelModal'] }, [
        _c('div', { staticClass: ['galleryDelPanel'] }, [
          _c('text', { staticClass: ['galleryDelTitle'] },
            [_vm._v('删除这张图片？ ' + _vm._s(gCur.name))]),
          _c('div', { staticClass: ['galleryDelRow'] }, [
            _c('div', { staticClass: ['askBtn', 'askCancel'],
                        on: { click: function () { _vm.galleryDelConfirm(); } } }, [
              _c('text', { staticClass: ['askText'],
                           on: { click: function () { _vm.galleryDelConfirm(); } } },
                [_vm._v('删除')])
            ]),
            _c('div', { staticClass: ['askBtn', 'askWait'],
                        on: { click: function () { _vm.galleryDelCancel(); } } }, [
              _c('text', { staticClass: ['askText'],
                           on: { click: function () { _vm.galleryDelCancel(); } } },
                [_vm._v('取消')])
            ])
          ])
        ])
      ]));
    }

    children.push(_c('div', { staticClass: ['galleryModal'] }, gModalChildren));
  }

  return _c('div', { staticClass: ['root'] }, children);
};

