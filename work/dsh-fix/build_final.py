# -*- coding: utf-8 -*-
"""生成最终交付修复包：appid 用原版 8001891010070002，覆盖安装即修好桌面图标。

复用 build_F.py 已验证的源码改造（保留 global / 删 fs 静态导入 / 容错 loadModule）
与 -M global 字节码编译。产物：work/dsh-fix/dsh_pen_fixed.amr
"""
import os, sys, json, zipfile, hashlib
import build_F

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
SRC_ICON = os.path.join(ROOT, 'work', 'dsh-miniapp-device', 'ios_icon.png')
APPID = '8001891010070002'   # 原版 appid：覆盖后桌面图标直接可用
OUT = os.path.join(HERE, 'dsh_pen_fixed.amr')


def md5(b):
    return hashlib.md5(b).hexdigest()


def main():
    # 1) 生成修复源码（与 F 完全一致，最小改动）
    # 注：曾试补 `App.meta.isSingleJsBundle = true;`（aiot-vue-cli 单 bundle 会生成），
    # 但残留 `TypeError: not a function (jsfm-nvue.js:368)` 依旧，且该错误在其它
    # 正常 app 也出现 → 判为框架层噪声，与本 app 无关，故回退，保持最小改动。
    js = build_F.make_js()
    fjs = os.path.join(HERE, 'app.final.js')
    open(fjs, 'w', encoding='utf-8', newline='\n').write(js)
    print('final js: %d B' % len(js.encode('utf-8')))

    # 2) qjsc -m -M global 编译成 app.js.bin
    binp = os.path.join(HERE, 'app.final.js.bin')
    if not build_F.qjsc_compile(fjs, binp, ['-M', 'global']):
        sys.exit(1)
    jsbin = open(binp, 'rb').read()

    # 3) 组装 amr（ZIP），appid=原版，带 props.addDesktop 顺带修桌面链路
    cert = {'app.js.bin': {'size': len(jsbin), 'md5': md5(jsbin)}}
    plat = ['almond_platform','apollo_platform','cherry_platform','coco_platform',
        'd2_platform','d3_platform','exam_platform','hermes_platform','hermes_plus_platform',
        'kiwi_platform','mango_platform','melon_platform','olive_platform','orange_platform',
        'p6_platform','peach_platform','pear_platform','pineapple_platform','plum_platform',
        'popcorn_platform','x3s_platform','y02_1_platform','y02_platform','y03_platform',
        'y05_platform','y06_platform','y07_platform','y08_platform','y09_platform',
        'y09p_platform','y11_platform','y24_platform']
    manifest = {
        'appName': '笔上DSH', 'version': '1.1.2', 'appid': APPID,
        'icon': 'ios_icon.png',
        'quickjs': {'version': '20200705', 'bigNum': False},
        'single-js-bundle': True,
        'props': {'addDesktop': {p: True for p in plat}},
        'cert': cert,
    }
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('manifest.json', json.dumps(manifest, indent=2, ensure_ascii=False))
        z.writestr('app.js.bin', jsbin)
        z.writestr('ios_icon.png', open(SRC_ICON, 'rb').read())
    print('BUILT %s (%d B)' % (OUT, os.path.getsize(OUT)))
    print('appid=%s  cert=%s' % (APPID, cert))


if __name__ == '__main__':
    main()
