#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PenBili 播放器移植 —— 构建脚本（v4：直接复用 PenBili 原包骨架）

思路：
  以设备上 PenBili 2.3.0 的真实包为骨架（它已被证明能加载），
  只把 app.js.bin 换成我们自己编译的（设备端 qjsc_cvi 产出 tag=0x01），
  保持 base-page / index / player 等文件原样，让框架走完全相同的加载路径。
"""

# --- repo-root guard ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import os
import json
import hashlib
import zipfile
import subprocess
import argparse

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(SCRIPT_DIR, 'src')
DIST = os.path.join(SCRIPT_DIR, 'dist')

ADB = os.environ.get('ADB_PATH', r'E:\A DL\adb.exe')
QJSC_CVI = os.path.join(SCRIPT_DIR, 'tools', 'qjsc_cvi')
PEN_DIR = os.path.join(_ROOT, 'work', 'analysis', 'penbili', 'a')
OUT_DIR = os.path.join(_ROOT, 'releases', 'port')

APPID = '8002026091900005'
APP_NAME = 'PenBili-port'
LIBS_PATH = '/oem/YoudaoDictPen/output/libs'

# 只替换 app.js.bin，其余保持 PenBili 原样
SOURCES = ('base_page_es5.js', 'index_page.js', 'app.js')


def md5(b):
    return hashlib.md5(b).hexdigest()


def read(p):
    with open(p, 'rb') as f:
        return f.read()


def write(p, b):
    d = os.path.dirname(p)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(p, 'wb') as f:
        f.write(b)


def adb(*args, timeout=180, check=False):
    p = subprocess.run([ADB, *args], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=timeout)
    out = (p.stdout or '') + (p.stderr or '')
    if check and p.returncode != 0:
        raise SystemExit('adb failed: %s' % out)
    return p.returncode, out


def sh(cmd, timeout=180):
    return adb('shell', cmd, timeout=timeout)[1]


def compile_on_device(src_path):
    adb('push', QJSC_CVI, '/tmp/qjsc_cvi', check=True)
    sh('chmod +x /tmp/qjsc_cvi')
    adb('push', src_path, '/tmp/app_source.js', check=True)
    env = 'LD_LIBRARY_PATH=/usr/lib:%s' % LIBS_PATH
    _, out = adb('shell', 'cd /tmp && %s ./qjsc_cvi /tmp/app_source.js /tmp/app.bin; echo RC=$?' % env)
    print('  ' + out.strip().replace('\n', '\n  '))
    if 'RC=0' not in out:
        raise SystemExit('设备端编译失败')
    local = os.path.join(DIST, 'app_device.bin')
    adb('pull', '/tmp/app.bin', local, check=True)
    bc = read(local)
    if bc[0] != 0x01:
        raise SystemExit('tag 不是 0x01: 0x%02x' % bc[0])
    print('  bytecode: %d B  tag=0x%02x' % (len(bc), bc[0]))
    return bc


def package(bc, version):
    """以 PenBili 原包为骨架，只替换 app.js.bin。"""
    files = {}
    for dp, dn, fn in os.walk(PEN_DIR):
        for f in fn:
            full = os.path.join(dp, f)
            rel = os.path.relpath(full, PEN_DIR).replace('\\', '/')
            if rel in ('manifest.json', 'app.js.bin'):
                continue
            files[rel] = read(full)

    files['app.js.bin'] = bc

    cert = {n: {'size': len(d), 'md5': md5(d)} for n, d in files.items()}
    manifest = {
        'appName': APP_NAME,
        'version': version,
        'appid': APPID,
        'icon': 'app_icon.png',
        'quickjs': {'version': '20200705', 'bigNum': False},
        'cert': cert,
    }
    files['manifest.json'] = json.dumps(manifest, indent=2, ensure_ascii=False).encode('utf-8')

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, 'PenBili-player.%s.amr' % version)
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(files):
            z.writestr(n, files[n])
    print('  %d 条目, %.2f MB' % (len(files), os.path.getsize(out) / 1024 / 1024))
    for n in sorted(files):
        print('    %-40s %9d' % (n, len(files[n])))
    return out


def install(amr):
    adb('push', amr, '/tmp/tool_install.amr', check=True)
    _, out = adb('shell', 'LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli install /tmp/tool_install.amr' % LIBS_PATH)
    print('  ' + out.strip())
    _, out2 = adb('shell', 'LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli start %s' % (LIBS_PATH, APPID))
    print('  ' + out2.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-v', '--version', default='2.0.0')
    ap.add_argument('--no-install', action='store_true')
    args = ap.parse_args()

    os.makedirs(DIST, exist_ok=True)
    print('=== 1. 拼装 app.js ===')
    parts = [read(os.path.join(SRC, n)).decode('utf-8') for n in SOURCES]
    src = '\n\n'.join(parts)
    src_path = os.path.join(DIST, 'app_source.js')
    write(src_path, src.encode('utf-8'))
    print('  %d bytes' % len(src))

    print('\n=== 2. 设备端编译 ===')
    bc = compile_on_device(src_path)

    print('\n=== 3. 打包（复用 PenBili 骨架）===')
    amr = package(bc, args.version)

    if not args.no_install:
        print('\n=== 4. 安装 ===')
        install(amr)
    print('\nOK  %s' % amr)


if __name__ == '__main__':
    main()
