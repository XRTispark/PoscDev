# -*- coding: utf-8 -*-
"""omorashi.org 词典笔客户端 构建脚本（Windows / Linux 通用）。

用法:
    python3 build.py                 # 编译 + 打包
    python3 build.py --release       # 编译 + 打包 + 校验 + 复制到 releases/apps/
    python3 build.py --install       # 编译 + 打包 + 安装 + 启动（有 adb 设备时）
"""
import os
import sys
import json
import shutil
import zipfile
import hashlib
import subprocess
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(ROOT, '..', '..'))

APPID = '8001793430497121'
VERSION = '1.0.0'
APPNAME = 'omorashi'

MODULES = [
    ('app.js.bin', os.path.join(ROOT, 'app.js')),
    ('index.js.bin', os.path.join(ROOT, 'pages', 'index', 'index.js')),
]

SO_KEY = 'libs/libjsapi_bridge.so'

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


def find_qjsc():
    env = os.environ.get('QJSC')
    if env and os.path.isfile(env):
        return env
    win = os.path.join(ROOT, 'qjsc20200705.exe')
    if sys.platform.startswith('win') and os.path.isfile(win):
        return win
    lin = os.path.join(REPO, 'vendor', 'aiot-vue-cli', 'cli-libs', 'aiot-qjsc-tool',
                       'assets', 'bin', 'linux', 'qjsc20200705')
    if os.path.isfile(lin):
        return lin
    if os.path.isfile(win):
        return win
    raise SystemExit('找不到 qjsc20200705：\n'
                     '  Windows 把 qjsc20200705.exe 放到 %s\n'
                     '  Linux 确认 vendor/.../linux/qjsc20200705 存在，或设环境变量 QJSC' % ROOT)


def find_bridge_so():
    env = os.environ.get('BRIDGE_SO')
    if env and os.path.isfile(env):
        return env
    p = os.path.join(REPO, 'work', 'loli_ref', 'libjsapi_bridge.so')
    if os.path.isfile(p):
        return p
    win = r'E:\A CODING\LoliCVi\work\loli_ref\libjsapi_bridge.so'
    if os.path.isfile(win):
        return win
    raise SystemExit('找不到 libjsapi_bridge.so（缺它保存/播放/下载全废）：\n'
                     '  放到 work/loli_ref/libjsapi_bridge.so，或设置环境变量 BRIDGE_SO')


def find_adb():
    env = os.environ.get('ADB')
    if env:
        return env
    p = shutil.which('adb')
    if p:
        return p
    win = r'E:\A DL\adb.exe'
    if os.path.isfile(win):
        return win
    return 'adb'


def compile_module(qjsc, js_path, out_bin):
    """用 qjsc 编译单个 js 模块 -> .js.bin。必须在文件所在目录、用相对文件名。"""
    d = os.path.dirname(js_path)
    name = os.path.basename(js_path)
    cfile = os.path.join(d, name + '.c')
    cname = 'qjsc_' + re.sub(r'[^A-Za-z0-9_]', '_', name)

    r = subprocess.run([qjsc, '-m', '-M', 'bridge', '-N', cname, '-o', cfile, '-c', name],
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
    for junk in (out_bin + '.json', os.path.join(d, name + '.bin.json'), cfile + '.json'):
        if os.path.exists(junk):
            os.remove(junk)

    if data[0] != 0x01:
        raise SystemExit('%s 字节码版本 0x%02x，设备要求 0x01！用的 qjsc 不对'
                         % (name, data[0]))
    print('  %-20s %6d B' % (name, len(data)))
    return data


def verify_amr(amr):
    """打包后自检：清单/cert/字节码版本/bridge 都必须对，缺一个都装不上或功能废。"""
    with zipfile.ZipFile(amr) as z:
        names = z.namelist()
        for need in ('manifest.json', 'app.js.bin', 'index.js.bin', SO_KEY):
            if need not in names:
                raise SystemExit('AMR 缺少条目: %s' % need)
        man = json.loads(z.read('manifest.json').decode('utf-8'))
        if man.get('appid') != APPID or man.get('appName') != APPNAME:
            raise SystemExit('manifest appid/appName 不对')
        q = (man.get('quickjs') or {}).get('version')
        if q != '20200705':
            raise SystemExit('manifest quickjs.version=%r，需要 20200705' % q)
        add = ((man.get('props') or {}).get('addDesktop') or {})
        if len(add) < 30:
            raise SystemExit('props.addDesktop 不完整: %d' % len(add))
        cert = man.get('cert') or {}
        for k, v in cert.items():
            data = z.read(k)
            if len(data) != v.get('size') or hashlib.md5(data).hexdigest() != v.get('md5'):
                raise SystemExit('cert 校验失败: %s' % k)
        for jb in ('app.js.bin', 'index.js.bin'):
            data = z.read(jb)
            if data[0] != 0x01:
                raise SystemExit('%s 首字节不是 0x01' % jb)
        so = z.read(SO_KEY)
        if not (so[:4] == b'\x7fELF' and so[4] == 1 and
                int.from_bytes(so[18:20], 'little') == 40):
            raise SystemExit('bridge 不是 ELF32 ARM')
        if b'openSystemVideo' not in so or b'downloadFile' not in so:
            raise SystemExit('bridge 缺少 openSystemVideo/downloadFile')
    print('校验通过: %s' % os.path.basename(amr))


def publish_release(amr):
    outdir = os.path.join(REPO, 'releases', 'apps')
    os.makedirs(outdir, exist_ok=True)
    dst = os.path.join(outdir, os.path.basename(amr))
    shutil.copy2(amr, dst)
    data = open(dst, 'rb').read()
    print('发布: %s (%d B)' % (dst, len(data)))
    print('  md5    %s' % hashlib.md5(data).hexdigest())
    print('  sha256 %s' % hashlib.sha256(data).hexdigest())
    return dst


def build():
    qjsc = find_qjsc()
    if not os.access(qjsc, os.X_OK):
        os.chmod(qjsc, 0o755)
    so_src = find_bridge_so()
    print('编译模块:')
    files = {}
    for bin_name, src in MODULES:
        files[bin_name] = compile_module(qjsc, src, os.path.join(ROOT, bin_name))

    with open(so_src, 'rb') as f:
        files[SO_KEY] = f.read()
    print('  %-20s %6d B (bridge)' % (SO_KEY, len(files[SO_KEY])))

    cert = {k: {'size': len(v), 'md5': hashlib.md5(v).hexdigest()}
            for k, v in files.items()}
    manifest = {
        'appName': APPNAME,
        'version': VERSION,
        'appid': APPID,
        'icon': '',
        'quickjs': {'version': '20200705', 'bigNum': False},
        'props': PROPS,
        'cert': cert,
    }
    out = os.path.join(ROOT, '%s.%s.amr' % (APPNAME, VERSION))
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('manifest.json', json.dumps(manifest, indent=2, ensure_ascii=False))
        for k, v in files.items():
            z.writestr(k, v)
    verify_amr(out)
    print('\n输出: %s (%d B)' % (out, os.path.getsize(out)))
    return out


def adb(args):
    r = subprocess.run([find_adb()] + args, capture_output=True)
    return r.stdout.decode('utf-8', 'replace').strip()


def device_ready():
    try:
        out = adb(['devices'])
    except OSError:
        return []
    lines = [l for l in out.splitlines()[1:] if l.strip()]
    return [l for l in lines if '\tdevice' in l]


def install_and_run(amr):
    devs = device_ready()
    if not devs:
        raise SystemExit('没有设备在线（adb devices 为空）。先插上词典笔再跑 --install。')
    print('\n安装到设备:')
    adb(['push', amr, '/tmp/deploy.amr'])
    adb(['shell', 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs '
                  '/usr/bin/miniapp_cli uninstall %s' % APPID])
    print(' ', adb(['shell', 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs '
                             '/usr/bin/miniapp_cli install /tmp/deploy.amr']))
    print(' ', adb(['shell', 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs '
                             '/usr/bin/miniapp_cli start %s' % APPID]))


def main():
    if '-h' in sys.argv or '--help' in sys.argv:
        print(__doc__)
        return
    amr = build()
    if '--release' in sys.argv:
        publish_release(amr)
    if '--install' in sys.argv:
        install_and_run(amr)


if __name__ == '__main__':
    main()
