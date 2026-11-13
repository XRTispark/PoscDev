#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
browser-miniapp 构建（字节码版 v4）

结论（基于 loli 应用商店 test(x7p 浏览器) 参考实现 + 实机报错）：
  - 框架加载顺序：<name>.js.bin -> <name>.js -> /etc/miniapp/resources/framework/js_modules/<name>.js.bin
  - 最终要求 "bytecode function expected"，所以 **必须** 提供 .js.bin
  - 每个模块单独编译，模块名 = 包内文件名（含 .js）
  - App 侧用 App.meta / $falcon.__AppClazz / $falcon.__loadModuleDefault 三件套

模块对应关系：
  app.js                    -> app.js.bin        (入口)
  base-page-bd62aef9.js     -> base-page-bd62aef9.js.bin
  index.js                  -> index.js.bin      (页面)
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
DIST = os.path.join(SCRIPT_DIR, 'dist')
LIBS = os.path.join(_ROOT, 'libs')
OUT_DIR = os.path.join(_ROOT, 'releases', 'apps')
QJSC = os.path.join(_ROOT, 'projects', 'browser-miniapp', 'tools', 'qjsc_mod')

ADB = os.environ.get('ADB_PATH', r'E:\A DL\adb.exe')
LIBS_PATH = '/oem/YoudaoDictPen/output/libs'

APPID = '8001793132491307'
APP_NAME = '浏览器'

# (包内 .js 名, 本地源码) -> 编译产物 <name>.js.bin
MODULES = [
    ('app.js', 'app.js'),
    ('base-page-bd62aef9.js', 'base-page-bd62aef9.js'),
    ('index.js', 'index_min.js'),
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


def compile_module(src_bytes, modname, out_local, deps=()):
    """设备端编译：modname 必须与包内文件名完全一致（含 .js）。

    QuickJS 在 COMPILE_ONLY 阶段也会解析 import，所以依赖模块必须先放到
    同一个目录，否则报 "could not load module"。
    """
    os.makedirs(DIST, exist_ok=True)
    adb('push', QJSC, '/tmp/qjsc_cvi', check=True)
    sh('chmod +x /tmp/qjsc_cvi')

    env = 'LD_LIBRARY_PATH=/usr/lib:%s' % LIBS_PATH

    # 1) 依赖模块先落地（文件名 = 模块名）
    for dep_name, dep_bytes in deps:
        tmp = os.path.join(DIST, dep_name)
        with open(tmp, 'wb') as f:
            f.write(dep_bytes)
        adb('push', tmp, '/tmp/' + dep_name, check=True)

    # 2) 源码：文件名必须与模块名一致，否则 import './xxx.js' 的相对解析会失败
    tmp_src = os.path.join(DIST, modname)
    with open(tmp_src, 'wb') as f:
        f.write(src_bytes)
    adb('push', tmp_src, '/tmp/' + modname, check=True)

    _, out = adb('shell', 'cd /tmp && %s ./qjsc_cvi /tmp/%s /tmp/bc_out.bin %s'
                 % (env, modname, modname))
    if 'saved:' not in out:
        print(out)
        raise SystemExit('设备端编译失败: %s' % modname)
    adb('pull', '/tmp/bc_out.bin', out_local, check=True)

    bc = read(out_local)
    if bc[0] != 0x01:
        raise SystemExit('%s tag 不是 0x01: 0x%02x' % (modname, bc[0]))
    return bc


def build(version, with_so=True):
    print('=== 1. 设备端编译字节码 ===')
    files = {}
    # 先读全部源码，供依赖解析
    sources = {}
    for modname, local in MODULES:
        p = os.path.join(SRC, local)
        if not os.path.isfile(p):
            raise SystemExit('缺少源文件: %s' % p)
        sources[modname] = read(p)

    for modname, local in MODULES:
        deps = [(n, b) for n, b in sources.items() if n != modname]
        bc = compile_module(sources[modname], modname,
                            os.path.join(DIST, modname + '.bin'), deps=deps)
        files[modname + '.bin'] = bc
        print('  %-32s %7d B  tag=0x%02x' % (modname + '.bin', len(bc), bc[0]))

    print('\n=== 2. 图标与原生库 ===')
    icon = read(os.path.join(SCRIPT_DIR, 'icon.png'))
    files['icon.png'] = icon
    print('  %-32s %7d B' % ('icon.png', len(icon)))
    if with_so:
        so = read(os.path.join(LIBS, 'installed_cvi_spell.so'))
        files['libs/libjsapi_bridge.so'] = so
        print('  %-32s %7d B' % ('libs/libjsapi_bridge.so', len(so)))

    print('\n=== 3. 打包 ===')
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

    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, 'browser-miniapp.%s.amr' % version)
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
    logs = sh(r"tail -80 /userdata/applog/YD_PEN_APP.log | grep -aE '\[browser\]|SyntaxError|TypeError|ReferenceError|invalid|bytecode|Vue Error' ")
    print(logs.rstrip() or '  (无匹配行)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-v', '--version', default='4.0.0')
    ap.add_argument('--no-install', action='store_true')
    args = ap.parse_args()

    amr = build(args.version)
    if not args.no_install:
        install_and_start(amr)
    print('\nOK  %s' % amr)


if __name__ == '__main__':
    main()
