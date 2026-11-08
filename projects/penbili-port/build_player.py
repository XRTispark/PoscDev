#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PenBili 播放器适配 —— 构建脚本（A 方案）

以设备上可运行的 PenBili 原包为骨架：
  · app.js / base-page / index 等保持原样（它们满足 falcon 约定）
  · 只替换 player-<hash>.js.bin 为我们的适配层（设备端编译，tag=0x01）
  · manifest 里 player 条目的名字必须与替换后文件名一致
"""

# --- repo-root guard ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')):
    parent = _os.path.dirname(_ROOT)
    if parent == _ROOT:
        break
    _ROOT = parent
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import os
import json
import hashlib
import zipfile
import subprocess
import argparse
import shutil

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

PLAYER_SRC = 'player_probe.js'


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


def compile_on_device(local_js, remote_name, module_name):
    adb('push', QJSC_CVI, '/tmp/qjsc_cvi', check=True)
    sh('chmod +x /tmp/qjsc_cvi')
    adb('push', local_js, '/tmp/' + remote_name, check=True)
    env = 'LD_LIBRARY_PATH=/usr/lib:%s' % LIBS_PATH
    # 第 4 个参数是模块名，必须与设备期望的文件名一致
    cmd = ('cd /tmp && %s ./qjsc_cvi /tmp/%s /tmp/%s.bin "%s"; echo RC=$?'
           % (env, remote_name, remote_name, module_name))
    _, out = adb('shell', cmd)
    print('  ' + out.strip().replace('\n', '\n  '))
    if 'RC=0' not in out:
        raise SystemExit('设备端编译失败')
    local = os.path.join(DIST, remote_name + '.bin')
    adb('pull', '/tmp/%s.bin' % remote_name, local, check=True)
    bc = read(local)
    if bc[0] != 0x01:
        raise SystemExit('tag 不是 0x01: 0x%02x' % bc[0])
    return bc


def find_player_name():
    """从原包 manifest 里找出 player 的条目名。"""
    m = json.load(open(os.path.join(PEN_DIR, 'manifest.json'), encoding='utf-8-sig'))
    for k in m['cert']:
        if k.startswith('player') and k.endswith('.js.bin'):
            return k
    raise SystemExit('原包里找不到 player-*.js.bin')


def package(player_bc, player_name, version):
    files = {}
    for dp, dn, fn in os.walk(PEN_DIR):
        for f in fn:
            full = os.path.join(dp, f)
            rel = os.path.relpath(full, PEN_DIR).replace('\\', '/')
            if rel == 'manifest.json':
                continue
            if rel == player_name:
                continue          # 用我们的替换
            files[rel] = read(full)

    files[player_name] = player_bc

    cert = {n: {'size': len(d), 'md5': md5(d)} for n, d in files.items()}
    src_manifest = json.load(open(os.path.join(PEN_DIR, 'manifest.json'), encoding='utf-8-sig'))
    manifest = {
        'appName': APP_NAME,
        'version': version,
        'appid': APPID,
        'icon': src_manifest.get('icon', 'app_icon.png'),
        'quickjs': src_manifest.get('quickjs', {'version': '20200705', 'bigNum': False}),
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
    print('  %d 条目, %.2f MB   (player -> %s)' % (len(files), os.path.getsize(out) / 1024 / 1024, player_name))
    return out


def install(amr):
    adb('push', amr, '/tmp/tool_install.amr', check=True)
    _, out = adb('shell', 'LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli install /tmp/tool_install.amr' % LIBS_PATH)
    print('  ' + out.strip())
    _, out2 = adb('shell', 'LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli start %s' % (LIBS_PATH, APPID))
    print('  ' + out2.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-v', '--version', default='3.0.0')
    ap.add_argument('-s', '--source', default=PLAYER_SRC)
    ap.add_argument('--no-install', action='store_true')
    args = ap.parse_args()

    os.makedirs(DIST, exist_ok=True)
    src_path = os.path.join(SRC, args.source)
    if not os.path.exists(src_path):
        raise SystemExit('源文件不存在: %s' % src_path)

    player_name = find_player_name()
    print('=== 1. 目标 player 文件: %s ===' % player_name)

    print('\n=== 2. 设备端编译（模块名 = %s）===' % player_name)
    bc = compile_on_device(src_path, 'player_tmp', player_name)
    print('  bytecode: %d B tag=0x%02x' % (len(bc), bc[0]))

    print('\n=== 3. 打包 ===')
    amr = package(bc, player_name, args.version)

    if not args.no_install:
        print('\n=== 4. 安装并启动 ===')
        install(amr)
    print('\nOK  %s' % amr)


if __name__ == '__main__':
    main()
