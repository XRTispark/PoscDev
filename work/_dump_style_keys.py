# -*- coding: utf-8 -*-
"""Dump key style rule bodies from randompic index.js for documentation."""
import io
import re
import sys

path = r'E:\A CODING\LoliCVi\projects\randompic\pages\index\index.js'
s = io.open(path, encoding='utf-8').read()
i = s.index('var style_0')
seg = s[i:i + 12000]

keys = ['_', 'page', 'topbar', 'topbarTitle', 'topbarBtn', 'topbarBtnOn',
        'tabs', 'tab', 'tabOn', 'body', 'left', 'right', 'settingsHead',
        'settingsTitle', 'metaRow', 'metaStatus', 'metaText', 'btnPrimary',
        'btnSub', 'fullscreenLayer', 'fsBar', 'fsZoomText', 'fsStatusText',
        'galleryModal', 'galleryStage', 'galleryCanvas', 'galleryBar', 'imgBox']

for k in keys:
    pat = r'\n  ' + re.escape(k) + r': \{([^}]*)\}'
    m = re.search(pat, seg)
    if m:
        print(k, '=', ' '.join(m.group(1).split()))
    else:
        print(k, '= <not found>')
