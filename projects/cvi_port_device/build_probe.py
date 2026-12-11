#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建最小探针包，用于验证设备能否加载并渲染我方 JS。"""
import hashlib
import json
import os
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))


def find_root(start):
    cur = start
    while True:
        if os.path.isdir(os.path.join(cur, '.git')):
            return cur
        p = os.path.dirname(cur)
        if p == cur:
            return start
        cur = p


ROOT = find_root(HERE)
SO = os.path.join(ROOT, 'libs', 'installed_cvi_spell.so')
OUT = os.path.join(HERE, 'probe.1.0.0.amr')
APPID = '8001793132491999'

ICON = (b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
        b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xff\xff?'
        b'\x00\x05\xfe\x02\xfe\xa3\x00\x00\x00\x00IEND\xaeB`\x82')


def md5(d):
    return hashlib.md5(d).hexdigest()


def main():
    src = os.path.join(HERE, 'src', 'probe.js')
    with open(src, encoding='utf-8') as f:
        js = f.read()

    tmp = os.path.join(HERE, '_probe_bundle.js')
    with open(tmp, 'w', encoding='utf-8', newline='\n') as f:
        f.write(js)

    r = subprocess.run([sys.executable, os.path.join(HERE, 'compile_qjs.py'), tmp, tmp + '.bin'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace',
                       env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
    print(r.stdout)
    if r.returncode != 0:
        print(r.stderr)
        return 1

    with open(tmp + '.bin', 'rb') as f:
        bc = f.read()
    print('字节码 %d bytes  首字节=%d' % (len(bc), bc[0]))

    so = open(SO, 'rb').read()
    manifest = {
        'appName': '探针',
        'version': '1.0.0',
        'appid': APPID,
        'icon': 'ios_icon.png',
        'quickjs': {'version': '20200705', 'bigNum': False},
        'cert': {
            'app.js.bin': {'size': len(bc), 'md5': md5(bc)},
            'ios_icon.png': {'size': len(ICON), 'md5': md5(ICON)},
            'libs/libjsapi_bridge.so': {'size': len(so), 'md5': md5(so)},
        },
    }
    mb = json.dumps(manifest, indent=2, ensure_ascii=False).encode('utf-8')

    if os.path.exists(OUT):
        os.remove(OUT)
    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('app.js.bin', bc)
        z.writestr('ios_icon.png', ICON)
        z.writestr('libs/libjsapi_bridge.so', so)
        z.writestr('manifest.json', mb)

    for p in (tmp, tmp + '.bin'):
        try:
            os.remove(p)
        except OSError:
            pass

    print('输出: %s (%.2f MB)' % (OUT, os.path.getsize(OUT) / 1024 / 1024))
    print('安装:')
    print('  adb push "%s" /tmp/tool_install.amr' % OUT)
    print('  adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/tool_install.amr"')
    print('  adb shell "miniapp_cli start %s"' % APPID)
    return 0


if __name__ == '__main__':
    sys.exit(main())
