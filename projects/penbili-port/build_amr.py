#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PenBili 播放器移植 —— 构建脚本（v2）

目标 appid = 8002026091900005（PenBili 8002026091900004 + 1）

要点：
 1. 单文件 bundle：base_page + index_page + app，全部拼进一个 app.js.bin
 2. 按设备 falcon 约定导出：__AppClazz + __loadModuleDefault
 3. qjsc -c 生成 C，再从 C 提取字节码；把 tag 0x02(MODULE) 改 0x01(FUNCTION_BYTECODE)
 4. 原生库：loli bridge（播放）+ PenBili httpjson（网络）
 5. manifest cert = size + md5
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
import re
import sys
import json
import hashlib
import zipfile
import subprocess
import argparse

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(SCRIPT_DIR, 'src')
DIST = os.path.join(SCRIPT_DIR, 'dist')

QJSC = os.path.join(_ROOT, 'vendor', 'quickjs-win64', 'bin', 'qjsc.exe')
LOLI_SO = os.path.join(_ROOT, 'libs', 'installed_cvi_v2089.so')
PEN_DIR = os.path.join(_ROOT, 'work', 'analysis', 'penbili', 'a')
OUT_DIR = os.path.join(_ROOT, 'releases', 'port')

APPID = '8002026091900005'
APP_NAME = 'PenBili-port'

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


def bundle(version):
    parts = []
    for name in SOURCES:
        parts.append(read(os.path.join(SRC, name)).decode('utf-8'))
    src = '\n\n'.join(parts)
    out = os.path.join(DIST, 'app_source.js')
    write(out, src.encode('utf-8'))
    print('  bundle: %d bytes (%d files)' % (len(src), len(SOURCES)))
    return out


def compile_bc(src_path):
    cfile = os.path.join(DIST, 'bc.c')
    if os.path.exists(cfile):
        os.remove(cfile)
    r = subprocess.run([QJSC, '-c', '-o', cfile, src_path],
                       capture_output=True, text=True, cwd=DIST)
    if r.stderr.strip():
        print('  [qjsc stderr] ' + r.stderr.strip()[:400])
    if not os.path.exists(cfile):
        raise SystemExit('qjsc 未产出 C 文件')

    csrc = read(cfile).decode('utf-8', 'replace')
    m = re.search(r'const\s+uint8_t\s+[A-Za-z0-9_]+[\s\S]*?=\s*\{([^}]*)\}', csrc)
    if not m:
        raise SystemExit('未找到字节码数组')
    vals = re.findall(r'0x([0-9a-fA-F]{2})', m.group(1))
    bc = bytearray(int(v, 16) for v in vals)
    orig_tag = bc[0]
    # 设备侧一律使用 FUNCTION_BYTECODE(0x01)，qjsc 默认给 MODULE(0x02)
    if bc[0] == 0x02:
        bc[0] = 0x01
    print('  bytecode: %d bytes  tag 0x%02x -> 0x%02x' % (len(bc), orig_tag, bc[0]))
    return bytes(bc)


def build(version):
    os.makedirs(DIST, exist_ok=True)
    print('=== 1. 拼装 JS ===')
    src_path = bundle(version)

    print('\n=== 2. 编译字节码 ===')
    bc = compile_bc(src_path)

    print('\n=== 3. 组装文件 ===')
    files = {}
    files['app.js.bin'] = bc
    files['ios_icon.png'] = read(os.path.join(PEN_DIR, 'app_icon.png'))

    if not os.path.exists(LOLI_SO):
        raise SystemExit('缺少 loli 库: %s' % LOLI_SO)
    files['libs/libjsapi_bridge.so'] = read(LOLI_SO)
    p = os.path.join(PEN_DIR, 'libs', 'arm-coco', 'libjsapi_httpjson.so')
    if os.path.exists(p):
        files['libs/libjsapi_httpjson.so'] = read(p)

    cert = {n: {'size': len(d), 'md5': md5(d)} for n, d in files.items()}
    manifest = {
        'appName': APP_NAME,
        'version': version,
        'appid': APPID,
        'icon': 'ios_icon.png',
        'quickjs': {'version': '20200705', 'bigNum': False},
        'cert': cert,
    }
    files['manifest.json'] = json.dumps(manifest, indent=2, ensure_ascii=False).encode('utf-8')

    for n in sorted(cert):
        print('  %-34s %9d  %s' % (n, cert[n]['size'], cert[n]['md5']))

    print('\n=== 4. 打包 ===')
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, 'PenBili-player.%s.amr' % version)
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(files):
            z.writestr(n, files[n])
    print('  输出: %s' % out)
    print('  %d 条目, %.2f MB' % (len(files), os.path.getsize(out) / 1024 / 1024))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('-v', '--version', default='1.0.2')
    args = ap.parse_args()
    out = build(args.version)
    print('\nOK  %s' % out)


if __name__ == '__main__':
    main()
