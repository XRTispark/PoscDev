#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
browser-miniapp 构建（纯 JS 源码版）

参照 loli 应用商店的 test(x7p 浏览器) 包结构（appid 8001779591038449）：
  - app.js / base-page-<hash>.js / index.js 都是 **JS 源码**，不是 .js.bin 字节码
  - app.js 里 App.meta 声明 pages，$falcon.__loadModuleDefault 用 import() 动态加载
  - 框架直接执行源码，因此不需要设备端字节码编译

用法：
  python projects/browser-miniapp/build_js.py -v 3.0.0
  python projects/browser-miniapp/build_js.py -v 3.0.0 --no-install
"""
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)

import os
import json
import hashlib
import zipfile
import argparse
import subprocess

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(SCRIPT_DIR, 'src')
LIBS = os.path.join(_ROOT, 'libs')
OUT_DIR = os.path.join(_ROOT, 'releases', 'apps')
WORK = os.path.join(_ROOT, 'work', 'browser_build')

ADB = os.environ.get('ADB_PATH', r'E:\A DL\adb.exe')
LIBS_PATH = '/oem/YoudaoDictPen/output/libs'

APPID = '8001793132491307'
APP_NAME = '浏览器'

# (包内路径, 本地源文件)
MODULES = [
    ('app.js', 'app.js'),
    ('base-page-bd62aef9.js', 'base-page-bd62aef9.js'),
    ('index.js', 'index.js'),
]


def md5(b):
    return hashlib.md5(b).hexdigest()


def read(p):
    with open(p, 'rb') as f:
        return f.read()


def adb(*args, timeout=240, check=False):
    p = subprocess.run([ADB, *args], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=timeout)
    out = (p.stdout or '') + (p.stderr or '')
    if check and p.returncode != 0:
        raise SystemExit('adb failed: %s' % out)
    return p.returncode, out


def sh(cmd, timeout=240):
    return adb('shell', cmd, timeout=timeout)[1]


def build(version, with_so=True):
    files = {}

    print('=== 1. 收集 JS 模块 ===')
    for arc, local in MODULES:
        p = os.path.join(SRC, local)
        if not os.path.isfile(p):
            raise SystemExit('缺少源文件: %s' % p)
        data = read(p)
        files[arc] = data
        print('  %-30s %7d B' % (arc, len(data)))

    print('\n=== 2. 图标与原生库 ===')
    icon = read(os.path.join(SCRIPT_DIR, 'icon.png'))
    files['icon.png'] = icon
    print('  %-30s %7d B' % ('icon.png', len(icon)))

    if with_so:
        so = read(os.path.join(LIBS, 'installed_cvi_spell.so'))
        files['libs/libjsapi_bridge.so'] = so
        print('  %-30s %7d B' % ('libs/libjsapi_bridge.so', len(so)))

    manifest = {
        'appName': APP_NAME,
        'version': version,
        'appid': APPID,
        'icon': 'icon.png',
        'quickjs': {'version': '20200705', 'bigNum': False},
        'props': {},
    }
    manifest['cert'] = {n: {'size': len(d), 'md5': md5(d)} for n, d in files.items()}
    files['manifest.json'] = json.dumps(manifest, indent=2, ensure_ascii=False).encode('utf-8')

    print('\n=== 3. 打包 ===')
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, 'browser-miniapp-js.%s.amr' % version)
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(files):
            z.writestr(n, files[n])
    print('  %d 条目, %.2f MB -> %s' % (len(files), os.path.getsize(out) / 1024 / 1024, out))
    return out


def install_and_start(amr, wait=6):
    print('\n=== 4. 安装并启动 ===')
    adb('push', amr, '/tmp/tool_install.amr', check=True)
    out = sh('LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli install /tmp/tool_install.amr' % LIBS_PATH)
    print('  ' + out.strip().replace('\n', ' '))
    out2 = sh('LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli start %s' % (LIBS_PATH, APPID))
    print('  ' + out2.strip().replace('\n', ' '))
    subprocess.run(['cmd', '/c', 'timeout', '/t', str(wait)], capture_output=True)

    print('\n=== 5. 日志 ===')
    logs = sh(r"tail -60 /userdata/applog/YD_PEN_APP.log | grep -aE '\[browser\]|SyntaxError|TypeError|ReferenceError|invalid|jsfm|Vue Error' ")
    print(logs.rstrip() or '  (无匹配行)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-v', '--version', default='3.0.0')
    ap.add_argument('--no-install', action='store_true')
    args = ap.parse_args()

    amr = build(args.version)
    if not args.no_install:
        install_and_start(amr)
    print('\nOK  %s' % amr)


if __name__ == '__main__':
    main()
