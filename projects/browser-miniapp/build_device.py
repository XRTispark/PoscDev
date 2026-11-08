# -*- coding: utf-8 -*-
"""
browser-miniapp 构建（设备端字节码版）

关键点（由 penbili-port 验证）：
  Windows 上直接调 libquickjs.dll 写出的字节码设备不认；
  必须在设备上用 tools/qjsc_cvi（MODULE 模式）编译，才能得到可加载的 tag=0x01。
"""
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)

import os
import sys
import json
import hashlib
import zipfile
import subprocess
import argparse

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(SCRIPT_DIR, 'src')
DIST = os.path.join(SCRIPT_DIR, 'dist')
TOOLS = os.path.join(_ROOT, 'projects', 'penbili-port', 'tools', 'qjsc_cvi')
LIBS = os.path.join(_ROOT, 'libs')
OUT_DIR = os.path.join(_ROOT, 'releases', 'apps')

ADB = os.environ.get('ADB_PATH', r'E:\A DL\adb.exe')
LIBS_PATH = '/oem/YoudaoDictPen/output/libs'

APPID_DEFAULT = '8001793132491307'
APP_NAME = '浏览器'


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


def compile_on_device(src_bytes, modname, out_local):
    """把 JS 源码推到设备、用 qjsc_cvi 编译成 bytecode、拉回来。"""
    os.makedirs(DIST, exist_ok=True)
    adb('push', TOOLS, '/tmp/qjsc_cvi', check=True)
    sh('chmod +x /tmp/qjsc_cvi')

    src_path = os.path.join(DIST, 'src_' + modname.replace('.', '_'))
    write(src_path, src_bytes)
    adb('push', src_path, '/tmp/bc_src.js', check=True)

    env = 'LD_LIBRARY_PATH=/usr/lib:%s' % LIBS_PATH
    _, out = adb('shell', 'cd /tmp && %s ./qjsc_cvi /tmp/bc_src.js /tmp/bc_out.bin %s' % (env, modname))
    if 'saved:' not in out:
        print(out)
        raise SystemExit('设备端编译失败: %s' % modname)
    adb('pull', '/tmp/bc_out.bin', out_local, check=True)

    bc = read(out_local)
    if bc[0] != 0x01:
        raise SystemExit('%s tag 不是 0x01: 0x%02x' % (modname, bc[0]))
    return bc


def build(appid, version, sources, with_so=True):
    """sources: [(模块名, 本地源码路径)]，第一个是 app.js。"""
    print('=== 1. 设备端编译字节码 ===')
    compiled = []
    for modname, path in sources:
        bc = compile_on_device(read(path), modname, os.path.join(DIST, modname + '.bin'))
        print('  %-24s %8d B  tag=0x%02x' % (modname + '.bin', len(bc), bc[0]))
        compiled.append((modname + '.bin', bc))

    print('\n=== 2. 组装包 ===')
    files = {}
    for name, bc in compiled:
        files[name] = bc

    icon = read(os.path.join(SCRIPT_DIR, 'icon.png'))
    files['ios_icon.png'] = icon

    if with_so:
        so = read(os.path.join(LIBS, 'installed_cvi_spell.so'))
        files['libs/libjsapi_bridge.so'] = so
        print('  libs/libjsapi_bridge.so  %8d B' % len(so))

    cert = {n: {'size': len(d), 'md5': md5(d)} for n, d in files.items()}
    manifest = {
        'appName': APP_NAME,
        'version': version,
        'appid': appid,
        'icon': 'ios_icon.png',
        'quickjs': {'version': '20200705', 'bigNum': False},
        'cert': cert,
    }
    files['manifest.json'] = json.dumps(manifest, indent=2, ensure_ascii=False).encode('utf-8')

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, 'browser-miniapp.%s.amr' % version)
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(files):
            z.writestr(n, files[n])
    print('  %d 条目, %.2f MB -> %s' % (len(files), os.path.getsize(out) / 1024 / 1024, out))
    return out


def install_and_start(amr, appid, wait=3):
    print('\n=== 3. 安装并启动 ===')
    adb('push', amr, '/tmp/tool_install.amr', check=True)
    out = sh('LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli install /tmp/tool_install.amr' % LIBS_PATH)
    print('  ' + out.strip().replace('\n', ' '))
    out2 = sh('LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli start %s' % (LIBS_PATH, appid))
    print('  ' + out2.strip().replace('\n', ' '))
    subprocess.run(['cmd', '/c', 'timeout', '/t', str(wait)], capture_output=True)
    print('\n=== 4. 日志（[BROWSER] / 报错）===')
    logs = sh(r"tail -40 /userdata/applog/YD_PEN_APP.log | grep -E 'BROWSER|SyntaxError|TypeError|ReferenceError|not a function|invalid|jsfm' ")
    print(logs.rstrip() or '  (无匹配行)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-v', '--version', default='2.0.0')
    ap.add_argument('--appid', default=APPID_DEFAULT)
    ap.add_argument('--probe', action='store_true', help='只编译探针 app')
    ap.add_argument('--no-install', action='store_true')
    args = ap.parse_args()

    if args.probe:
        sources = [('app.js', os.path.join(SRC, 'probe_app33.js'))]
    else:
        sources = [
            ('app.js', os.path.join(SRC, 'app_module.js')),
            ('index.js', os.path.join(SRC, 'index_page.js')),
        ]

    amr = build(args.appid, args.version, sources)
    if not args.no_install:
        install_and_start(amr, args.appid)
    print('\nOK  %s' % amr)


if __name__ == '__main__':
    main()
