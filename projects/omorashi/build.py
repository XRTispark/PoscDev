# -*- coding: utf-8 -*-
"""omorashi.org 词典笔客户端 构建脚本（基于 randompic/build.py 实测链）。

用法:
    python build.py                # 编译 + 打包
    python build.py --install      # 编译 + 打包 + adb 安装 + 启动
    python build.py --vm           # 编译 + 打包 + 通过 dictpen-vm 的 dpctl 部署到本地 VM

Linux 下默认用仓库自带的 Linux 版 qjsc 与 work/loli_ref/libjsapi_bridge.so，
可用环境变量 QJSC / ADB / BRIDGE_SO 覆盖。
"""
import os
import sys
import json
import zipfile
import hashlib
import subprocess
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(ROOT))


def find_qjsc():
    if os.environ.get('QJSC'):
        return os.environ['QJSC']
    if os.name == 'nt':
        return os.path.join(ROOT, 'qjsc20200705.exe')
    return os.path.join(REPO, 'vendor', 'aiot-vue-cli', 'cli-libs', 'aiot-qjsc-tool',
                        'assets', 'bin', 'linux', 'qjsc20200705')


QJSC = find_qjsc()
ADB = os.environ.get('ADB') or (r'E:\A DL\adb.exe' if os.name == 'nt' else 'adb')
DPCTL = os.path.join(REPO, 'dictpen-vm', 'scripts', 'dpctl.py')

APPID = '8001793430497121'
VERSION = '1.0.0'
APPNAME = 'omorashi'

# 页面模块：包内文件名 -> 源文件
MODULES = [
    ('app.js.bin', os.path.join(ROOT, 'app.js')),
    ('index.js.bin', os.path.join(ROOT, 'pages', 'index', 'index.js')),
]

# loli 的 bridge：提供 Shell / Video / http.downloadFile 等原生能力
SO_SRC = os.environ.get('BRIDGE_SO') or (
    r'E:\A CODING\LoliCVi\work\loli_ref\libjsapi_bridge.so' if os.name == 'nt'
    else os.path.join(REPO, 'work', 'loli_ref', 'libjsapi_bridge.so'))
SO_KEY = 'libs/libjsapi_bridge.so'
WITH_SO = os.path.exists(SO_SRC)

# 桌面图标必需：缺 props 时 packages.json 记 props=null，从桌面点击启动会黑屏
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


def compile_module(js_path, out_bin):
    """用 qjsc 编译单个 js 模块 -> .js.bin。必须在文件所在目录、用相对文件名。"""
    d = os.path.dirname(js_path)
    name = os.path.basename(js_path)
    cfile = os.path.join(d, name + '.c')
    cname = 'qjsc_' + re.sub(r'[^A-Za-z0-9_]', '_', name)

    r = subprocess.run([QJSC, '-m', '-M', 'bridge', '-N', cname, '-o', cfile, '-c', name],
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
    # qjsc -c 会顺带写调试映射，必须清掉
    for junk in (out_bin + '.json', os.path.join(d, name + '.bin.json'), cfile + '.json'):
        if os.path.exists(junk):
            os.remove(junk)

    if data[0] != 0x01:
        raise SystemExit('%s 字节码版本 0x%02x，设备要求 0x01！用的 qjsc 不对'
                         % (name, data[0]))
    print('  %-20s %6d B' % (name, len(data)))
    return data


def build():
    print('编译模块:')
    files = {}
    for bin_name, src in MODULES:
        files[bin_name] = compile_module(src, os.path.join(ROOT, bin_name))

    if WITH_SO:
        with open(SO_SRC, 'rb') as f:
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

    print('\n输出: %s (%d B)' % (out, os.path.getsize(out)))
    return out


def adb(args):
    r = subprocess.run([ADB] + args, capture_output=True)
    return r.stdout.decode('utf-8', 'replace').strip()


def device_ready():
    out = adb(['devices'])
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
                             '/usr/bin/miniapp_cli start %s index' % APPID]))


def install_and_run_vm(amr):
    print('\n部署到本地 VM（dictpen-vm/dpctl）:')
    run = [sys.executable, DPCTL]
    subprocess.run(run + ['put', amr, '/tmp/deploy.amr'], check=True)
    cli = 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli '
    cmd = (cli + 'uninstall %s; ' % APPID + cli + 'install /tmp/deploy.amr; '
           + cli + 'start %s index' % APPID)
    subprocess.run(run + ['sh', '-c', cmd], check=True)


def main():
    amr = build()
    if '--install' in sys.argv:
        install_and_run(amr)
    if '--vm' in sys.argv:
        install_and_run_vm(amr)


if __name__ == '__main__':
    main()
