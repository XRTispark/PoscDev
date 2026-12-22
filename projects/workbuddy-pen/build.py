# -*- coding: utf-8 -*-
"""笔上 WorkBuddy —— S6P/CVI 词典笔小程序构建脚本（纯明文 JS，不需要 qjsc）

用法:
    python3 build.py             # 打包 -> workbuddy.0.1.0.amr
    python3 build.py --install   # 打包后 adb push/install/start
    python3 build.py --icon      # 重新生成占位图标 app_icon.png

产物结构:
    manifest.json   第一个条目，含 appName/version/appid/icon/quickjs/props/cert
    app.js          明文入口（single-js-bundle），cert 覆盖
    app_icon.png    桌面图标，不计入 cert
"""
import os
import sys
import json
import shutil
import zipfile
import hashlib
import subprocess
import struct
import zlib

ROOT = os.path.dirname(os.path.abspath(__file__))
APPID = '8001793430497131'
APPNAME = '笔上WorkBuddy'
VERSION = '0.1.0'
AMR = os.path.join(ROOT, 'workbuddy.%s.amr' % VERSION)

# 桌面点击必需：32 个平台键全开（缺 props 会黑屏）
PROPS = {
    'addDesktop': {
        'almond_platform': True, 'apollo_platform': True, 'cherry_platform': True,
        'coco_platform': True, 'd2_platform': True, 'd3_platform': True,
        'exam_platform': True, 'hermes_platform': True, 'hermes_plus_platform': True,
        'kiwi_platform': True, 'mango_platform': True, 'melon_platform': True,
        'olive_platform': True, 'orange_platform': True, 'p6_platform': True,
        'peach_platform': True, 'pear_platform': True, 'pineapple_platform': True,
        'plum_platform': True, 'popcorn_platform': True, 'x3s_platform': True,
        'y02_1_platform': True, 'y02_platform': True, 'y03_platform': True,
        'y05_platform': True, 'y06_platform': True, 'y07_platform': True,
        'y08_platform': True, 'y09_platform': True, 'y09p_platform': True,
        'y11_platform': True, 'y24_platform': True,
    }
}

# 包内文件 -> 源文件（相对 ROOT）
FILES = [
    ('app.js', 'app.js'),
]


def gen_icon(path, size=128):
    """生成一个蓝底 + 白色折线的占位图标（无第三方依赖）。"""
    rows = []
    for y in range(size):
        row = bytearray([0])  # filter type 0
        for x in range(size):
            # 背景：竖向渐变蓝
            b = 200 + int(40 * y / size)
            r = 30 + int(20 * x / size)
            g = 90 + int(50 * y / size)
            # 中间画一个白色 "W" 折线
            white = False
            if 24 <= y <= 100:
                t = (y - 24) / 76.0
                for k, (x0, x1) in enumerate([(28, 46), (46, 64), (64, 82), (82, 100)]):
                    if k % 2 == 0:
                        cx = x0 + (x1 - x0) * t
                    else:
                        cx = x1 - (x1 - x0) * t
                    if abs(x - cx) <= 3:
                        white = True
            if white:
                r, g, b = 255, 255, 255
            row += bytes([r, g, b])
        rows.append(bytes(row))
    raw = b''.join(rows)

    def chunk(tag, data):
        return (struct.pack('>I', len(data)) + tag + data +
                struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff))

    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(raw, 9))
    png += chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(png)


def ensure_icon():
    icon = os.path.join(ROOT, 'app_icon.png')
    if not os.path.exists(icon):
        gen_icon(icon)
    return icon


def build():
    icon = ensure_icon()
    files = {}
    for rel, src in FILES:
        p = os.path.join(ROOT, src)
        with open(p, 'rb') as f:
            files[rel] = f.read()
    with open(icon, 'rb') as f:
        icon_bytes = f.read()

    cert = {}
    for rel, data in files.items():
        cert[rel] = {'size': len(data), 'md5': hashlib.md5(data).hexdigest()}

    manifest = {
        'appName': APPNAME,
        'version': VERSION,
        'appid': APPID,
        'icon': 'app_icon.png',
        'quickjs': {'version': '20200705', 'bigNum': False},
        'single-js-bundle': True,
        'props': PROPS,
        'cert': cert,
    }

    if os.path.exists(AMR):
        os.remove(AMR)
    with zipfile.ZipFile(AMR, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('manifest.json', json.dumps(manifest, ensure_ascii=False, indent=2))
        for rel, data in files.items():
            z.writestr(rel, data)
        z.writestr('app_icon.png', icon_bytes)

    print('打包成功: %s (%d B)' % (AMR, os.path.getsize(AMR)))
    print('  appid=%s version=%s' % (APPID, VERSION))
    print('  cert=%d 项: %s' % (len(cert), ', '.join(sorted(cert))))
    return AMR


def adb_path():
    return os.environ.get('ADB') or shutil.which('adb') or 'adb'


def install():
    adb = adb_path()
    name = os.path.basename(AMR)
    steps = [
        [adb, 'push', AMR, '/tmp/' + name],
        [adb, 'shell', 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli uninstall %s' % APPID],
        [adb, 'shell', 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/%s' % name],
        [adb, 'shell', 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli start %s index' % APPID],
    ]
    for s in steps:
        print('+', ' '.join(s))
        r = subprocess.run(s, capture_output=True)
        out = (r.stdout + r.stderr).decode('utf-8', 'replace').strip()
        if out:
            print('  ' + out.replace('\n', '\n  '))
        if r.returncode != 0 and 'uninstall' not in ' '.join(s):
            print('  [warn] exit=%d（设备可能未连接）' % r.returncode)


if __name__ == '__main__':
    if '--icon' in sys.argv:
        gen_icon(os.path.join(ROOT, 'app_icon.png'))
        print('图标已生成')
    else:
        build()
        if '--install' in sys.argv:
            install()
