#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建运行时探针包：只测 bridge / execAsync 可用性。"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))


def find_root(start):
    cur = start
    while True:
        if os.path.isdir(os.path.join(cur, '.git')):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return start
        cur = parent


ROOT = find_root(HERE)
SRC = os.path.join(HERE, 'src')
SO = os.path.join(ROOT, 'libs', 'installed_cvi_spell.so')
OUT = os.path.join(HERE, 'probe_runtime.amr')
APPID = '8001793132492002'
QJSC_MOD = os.path.join(ROOT, 'projects', 'browser-miniapp', 'tools', 'qjsc_mod')
ADB = os.environ.get('ADB_PATH', r'E:\A DL\adb.exe')
LIBS = '/oem/YoudaoDictPen/output/libs'

ICON = (b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
        b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xff\xff?'
        b'\x00\x05\xfe\x02\xfe\xa3\x00\x00\x00\x00IEND\xaeB`\x82')


def md5(d):
    return hashlib.md5(d).hexdigest()


def adb(*a, timeout=180):
    p = subprocess.run([ADB] + list(a), capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=timeout)
    return p.returncode, (p.stdout or '') + (p.stderr or '')


def compile_mod(text, name, deps=()):
    d = tempfile.mkdtemp(prefix='probe_')
    adb('push', QJSC_MOD, '/tmp/qjsc_cvi')
    adb('shell', 'chmod +x /tmp/qjsc_cvi')
    for n, t in deps:
        p = os.path.join(d, n)
        open(p, 'w', encoding='utf-8', newline='\n').write(t)
        adb('push', p, '/tmp/' + n)
    p = os.path.join(d, name)
    open(p, 'w', encoding='utf-8', newline='\n').write(text)
    adb('push', p, '/tmp/' + name)
    rc, out = adb('shell', 'cd /tmp && LD_LIBRARY_PATH=/usr/lib:%s /tmp/qjsc_cvi /tmp/%s /tmp/bc.bin %s'
                  % (LIBS, name, name))
    if 'saved:' not in out:
        raise SystemExit('%s 编译失败:\n%s' % (name, out[:800]))
    lp = os.path.join(d, 'o.bin')
    adb('pull', '/tmp/bc.bin', lp)
    return open(lp, 'rb').read()


def main():
    base = open(os.path.join(SRC, 'base_page_es5.js'), encoding='utf-8').read()
    probe = open(os.path.join(SRC, 'probe_runtime.js'), encoding='utf-8').read()
    app = open(os.path.join(SRC, 'app_entry_es5.js'), encoding='utf-8').read()

    # app 模块里去掉对 index 的依赖（探针只用 __loadModuleDefault）
    app = app.replace("const pagePath = './' + fileName + '.js';", "const pagePath = './' + fileName + '.js';")

    mods = {
        'base-page-bd62aef9.js': base,
        'index.js': probe,
        'app.js': app,
    }

    files = {}
    for name, text in mods.items():
        deps = [(n, t) for n, t in mods.items() if n != name]
        bc = compile_mod(text, name, deps)
        if bc[0] != 1:
            raise SystemExit('%s tag 错' % name)
        files[name + '.bin'] = bc
        print('  %-30s %6d B' % (name + '.bin', len(bc)))

    so = open(SO, 'rb').read()
    files['ios_icon.png'] = ICON
    files['libs/libjsapi_bridge.so'] = so

    m = {
        'appName': '运行时探针', 'version': '1.0.0', 'appid': APPID,
        'icon': 'ios_icon.png',
        'quickjs': {'version': '20200705', 'bigNum': False},
        'props': {},
    }
    m['cert'] = {n: {'size': len(d), 'md5': md5(d)} for n, d in files.items()}
    files['manifest.json'] = json.dumps(m, indent=2, ensure_ascii=False).encode('utf-8')

    if os.path.exists(OUT):
        os.remove(OUT)
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(files):
            z.writestr(n, files[n])
    print('输出: %s (%.2f MB)' % (OUT, os.path.getsize(OUT) / 1024 / 1024))
    return 0


if __name__ == '__main__':
    sys.exit(main())
