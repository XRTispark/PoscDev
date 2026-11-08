#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
A2 方案：移除 PenBili 的 libjsapi_player.so，加入 loli 的 libjsapi_bridge.so，
观察 $falcon._modules / 全局 bridge 是否出现 Video。

包结构：
  app.js.bin              原版（满足 falcon 约定）
  base-page-*.js.bin      原版
  index.js.bin            原版（B 站接口可用）
  diag.js.bin             原版
  player-*.js.bin         我们的适配层（编译产出，模块格式）
  libs/libjsapi_httpjson.so       PenBili（网络）
  libs/libjsapi_bridge.so         loli（注册 Video/Audio/...）
  （移除 libjsapi_player.so）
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

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(SCRIPT_DIR, 'src')
DIST = os.path.join(SCRIPT_DIR, 'dist')

ADB = os.environ.get('ADB_PATH', r'E:\A DL\adb.exe')
QJSC_CVI = os.path.join(SCRIPT_DIR, 'tools', 'qjsc_cvi')
PEN_DIR = os.path.join(_ROOT, 'work', 'analysis', 'penbili', 'a')
LOLI_SO = os.path.join(_ROOT, 'libs', 'installed_cvi_v2089.so')
OUT_DIR = os.path.join(_ROOT, 'releases', 'port')

APPID = '8002026091900005'
APP_NAME = 'PenBili-port'
LIBS_PATH = '/oem/YoudaoDictPen/output/libs'

# 保留的原包文件
KEEP = {
    'app.js.bin',
    'base-page-dca68d51.js.bin',
    'index.js.bin',
    'diag.js.bin',
    'app_icon.png',
    'libs/arm-coco/libjsapi_httpjson.so',
    'libs/libjsapi_httpjson_1029717893.so',
}
PLAYER_SLOT = 'player-13790b74.js.bin'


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


def adb(*args, timeout=240, check=False):
    p = subprocess.run([ADB, *args], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=timeout)
    out = (p.stdout or '') + (p.stderr or '')
    if check and p.returncode != 0:
        raise SystemExit('adb failed: %s' % out)
    return p.returncode, out


def sh(cmd, timeout=240):
    return adb('shell', cmd, timeout=timeout)[1]


def compile_player(src_path, module_name):
    adb('push', QJSC_CVI, '/tmp/qjsc_cvi', check=True)
    sh('chmod +x /tmp/qjsc_cvi')
    adb('push', src_path, '/tmp/psrc.js', check=True)
    env = 'LD_LIBRARY_PATH=/usr/lib:%s' % LIBS_PATH
    cmd = ('cd /tmp && %s ./qjsc_cvi /tmp/psrc.js /tmp/pout.bin "%s"; echo RC=$?'
           % (env, module_name))
    _, out = adb('shell', cmd)
    print('  ' + out.strip().replace('\n', '\n  '))
    if 'RC=0' not in out:
        raise SystemExit('编译失败')
    local = os.path.join(DIST, 'a2_player.bin')
    adb('pull', '/tmp/pout.bin', local, check=True)
    bc = read(local)
    if bc[0] != 0x01:
        raise SystemExit('tag 不是 0x01: 0x%02x' % bc[0])
    return bc


def package(player_bc, version):
    files = {}
    for rel in KEEP:
        p = os.path.join(PEN_DIR, rel.replace('/', os.sep))
        if os.path.exists(p):
            files[rel] = read(p)
        else:
            raise SystemExit('原包缺少: %s' % rel)

    files[PLAYER_SLOT] = player_bc

    # loli 的 bridge（注册 Video/Audio/...）
    if not os.path.exists(LOLI_SO):
        raise SystemExit('缺少 loli 库: %s' % LOLI_SO)
    files['libs/libjsapi_bridge.so'] = read(LOLI_SO)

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
    out = os.path.join(OUT_DIR, 'PenBili-a2.%s.amr' % version)
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(files):
            z.writestr(n, files[n])

    print('  条目:')
    for n in sorted(files):
        print('    %-44s %10d' % (n, len(files[n])))
    print('  包大小 %.2f MB' % (os.path.getsize(out) / 1024 / 1024))
    return out


def install(amr):
    adb('push', amr, '/tmp/a2.amr', check=True)
    _, out = adb('shell', 'LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli install /tmp/a2.amr' % LIBS_PATH)
    print('  ' + out.strip())
    _, out2 = adb('shell', 'LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli start %s' % (LIBS_PATH, APPID))
    print('  ' + out2.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-v', '--version', default='4.0.0')
    ap.add_argument('-s', '--source', default='player_probe.js')
    ap.add_argument('--no-install', action='store_true')
    args = ap.parse_args()

    os.makedirs(DIST, exist_ok=True)
    src_path = os.path.join(SRC, args.source)
    if not os.path.exists(src_path):
        raise SystemExit('源不存在: %s' % src_path)

    print('=== 1. 编译 player 模块（模块名 = %s）===' % PLAYER_SLOT)
    bc = compile_player(src_path, PLAYER_SLOT)
    print('  bytecode %d B' % len(bc))

    print('\n=== 2. 打包（移除 player.so，加入 loli bridge.so）===')
    amr = package(bc, args.version)

    if not args.no_install:
        print('\n=== 3. 安装并启动 ===')
        install(amr)
    print('\nOK  %s' % amr)


if __name__ == '__main__':
    main()
