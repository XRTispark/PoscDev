# -*- coding: utf-8 -*-
"""笔上 WorkBuddy —— S6P/CVI 词典笔小程序构建

框架在 single-js-bundle 下加载的是 QuickJS 字节码 app.js.bin（首字节 0x01），
必须用 aiot 官方 qjsc20200705 编译，明文 app.js 不会被框架读取。

    python3 build.py             # 编译 + 打包
    python3 build.py --install   # 打包后 adb push/install/start
    python3 build.py --icon      # 重新生成占位图标
"""
import os
import re
import sys
import json
import shutil
import zipfile
import hashlib
import subprocess
import struct
import zlib

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(ROOT, '..', '..'))
APPID = '8001793430497131'
APPNAME = '笔上WorkBuddy'
VERSION = '0.2.0'
AMR = os.path.join(ROOT, 'workbuddy.%s.amr' % VERSION)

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

FILES = [('app.js.bin', 'app.js')]


def find_qjsc():
    env = os.environ.get('QJSC')
    if env and os.path.isfile(env):
        return env
    lin = os.path.join(REPO, 'vendor', 'aiot-vue-cli', 'cli-libs', 'aiot-qjsc-tool',
                       'assets', 'bin', 'linux', 'qjsc20200705')
    if os.path.isfile(lin):
        return lin
    win = os.path.join(ROOT, 'qjsc20200705.exe')
    if os.path.isfile(win):
        return win
    raise SystemExit('找不到 qjsc20200705（设 QJSC 环境变量或确认 vendor 下有 linux 版）')


def compile_module(qjsc, js_path, out_bin):
    """编译单个 js 模块 -> .js.bin。必须在文件所在目录、用相对文件名。"""
    d = os.path.dirname(js_path)
    name = os.path.basename(js_path)
    cfile = os.path.join(d, name + '.c')
    cname = 'qjsc_' + re.sub(r'[^A-Za-z0-9_]', '_', name)
    r = subprocess.run([qjsc, '-m', '-N', cname, '-o', cfile, '-c', name],
                       cwd=d, capture_output=True)
    if r.returncode != 0 or not os.path.exists(cfile):
        raise SystemExit('编译失败 %s:\n%s' % (name, r.stderr.decode('utf-8', 'replace')))
    txt = open(cfile, encoding='utf-8', errors='replace').read()
    m = re.search(r'const uint8_t\s+\w+\[\d+\]\s*=\s*\{(.*?)\};', txt, re.S)
    if not m:
        raise SystemExit('无法从 %s 提取字节数组' % cfile)
    vals = [int(x, 16) for x in re.findall(r'0x([0-9a-fA-F]{2})', m.group(1))]
    data = bytes(vals)
    open(out_bin, 'wb').write(data)
    os.remove(cfile)
    if data[0] != 0x01:
        raise SystemExit('%s 字节码版本 0x%02x，设备要求 0x01' % (name, data[0]))
    print('  %-20s %6d B' % (os.path.basename(out_bin), len(data)))
    return data


def gen_icon(path, size=128):
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            r = 30 + int(20 * x / size)
            g = 90 + int(50 * y / size)
            b = 200 + int(40 * y / size)
            white = False
            if 24 <= y <= 100:
                t = (y - 24) / 76.0
                for k, (x0, x1) in enumerate([(28, 46), (46, 64), (64, 82), (82, 100)]):
                    cx = x0 + (x1 - x0) * t if k % 2 == 0 else x1 - (x1 - x0) * t
                    if abs(x - cx) <= 3:
                        white = True
            if white:
                r, g, b = 255, 255, 255
            row += bytes([r, g, b])
        rows.append(bytes(row))
    raw = b''.join(rows)

    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(raw, 9))
    png += chunk(b'IEND', b'')
    with open(path, 'wb') as f:
        f.write(png)


def build():
    icon = os.path.join(ROOT, 'app_icon.png')
    if not os.path.exists(icon):
        gen_icon(icon)
    qjsc = find_qjsc()
    if not os.access(qjsc, os.X_OK):
        os.chmod(qjsc, 0o755)
    files = {}
    print('编译模块:')
    for rel, src in FILES:
        files[rel] = compile_module(qjsc, os.path.join(ROOT, src), os.path.join(ROOT, rel))
    with open(icon, 'rb') as f:
        icon_bytes = f.read()

    cert = {rel: {'size': len(d), 'md5': hashlib.md5(d).hexdigest()} for rel, d in files.items()}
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
    print('  appid=%s version=%s cert=%d' % (APPID, VERSION, len(cert)))
    return AMR


def install():
    adb = os.environ.get('ADB') or shutil.which('adb') or 'adb'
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
