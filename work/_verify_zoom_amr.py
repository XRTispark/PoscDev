# -*- coding: utf-8 -*-
"""静态校验：本轮缩放/选图栏改动已进入字节码，且无临时钩子残留。"""
import json, zipfile, hashlib

AMR = r'E:\A CODING\LoliCVi\projects\randompic\randompic.1.0.0.amr'
JS = r'E:\A CODING\LoliCVi\projects\randompic\pages\index\index.js'

z = zipfile.ZipFile(AMR)
names = z.namelist()
print('amr entries:', names)
man = json.loads(z.read('manifest.json'))
print('manifest keys:', sorted(man.keys()))
print('props platforms:', len(man['props']['addDesktop']))

for k in ('app.js.bin', 'index.js.bin', 'libs/libjsapi_bridge.so'):
    d = z.read(k)
    c = man['cert'][k]
    ok = (len(d) == c['size'] and hashlib.md5(d).hexdigest() == c['md5'])
    print('%-28s size=%-9d md5=%s cert=%s' % (k, len(d), hashlib.md5(d).hexdigest()[:12], 'OK' if ok else 'MISMATCH'))
    assert ok, k
b = z.read('index.js.bin')
print('index.js.bin first byte: 0x%02x %s' % (b[0], 'OK' if b[0] == 1 else 'BAD'))
assert b[0] == 1

src = open(JS, encoding='utf-8').read()
must = ['galleryZoomIn', 'galleryZoomOut', 'galleryZoomReset', 'galleryClampZoom',
        'onGalleryTouchStart', 'onGalleryTouchMove', 'onGalleryTouchEnd',
        'galleryZoomBtn', 'galleryZoomLabel', 'galleryCanvas', 'gZoomStyle',
        "height: '40px'", "height: '30px'", 'this.fsScale > 8', 'Math.min(8,',
        '1-8×']
for m in must:
    print('%-34s %s' % (m, 'OK' if m in src else 'MISSING'))
    assert m in src, m
for bad in ['GALLERYPROBE', 'SAVEPROBE', 'var VERIFY', 'armGalleryTimer', 'galleryTimer']:
    print('%-34s %s' % (bad, 'OK(absent)' if bad not in src else 'PRESENT!'))
    assert bad not in src, bad
print('\nALL STATIC CHECKS PASSED')
