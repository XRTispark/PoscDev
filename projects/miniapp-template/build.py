# -*- coding: utf-8 -*-
"""S6P / CVI miniapp 构建脚本（已在设备实测跑通）。

用法:
    python build.py                # 编译 + 打包
    python build.py --install      # 编译 + 打包 + adb 安装 + 启动
    python build.py --vm           # 编译 + 打包 + 通过 dictpen-vm 的 dpctl 部署到本地 VM

Linux 下默认用仓库自带的 Linux 版 qjsc（vendor/aiot-vue-cli/.../linux/qjsc20200705），
可用环境变量 QJSC / ADB 覆盖。
"""
import os
import sys
import json
import zipfile
import hashlib
import subprocess
import re

ROOT = os.path.dirname(os.path.abspath(__file__))


def find_qjsc():
    if os.environ.get('QJSC'):
        return os.environ['QJSC']
    if os.name == 'nt':
        return os.path.join(ROOT, 'qjsc20200705.exe')
    repo = os.path.dirname(os.path.dirname(ROOT))
    return os.path.join(repo, 'vendor', 'aiot-vue-cli', 'cli-libs', 'aiot-qjsc-tool',
                        'assets', 'bin', 'linux', 'qjsc20200705')


QJSC = find_qjsc()
ADB = os.environ.get('ADB') or (r'E:\A DL\adb.exe' if os.name == 'nt' else 'adb')
DPCTL = os.path.join(os.path.dirname(os.path.dirname(ROOT)), 'dictpen-vm', 'scripts', 'dpctl.py')

APPID = '8001793430497111'
VERSION = '1.0.0'
APPNAME = 'myapp'

# 页面模块：包内文件名 -> 源文件
MODULES = [
    ('app.js.bin', os.path.join(ROOT, 'app.js')),
    ('index.js.bin', os.path.join(ROOT, 'pages', 'index', 'index.js')),
]


def compile_module(js_path, out_bin):
    """用 qjsc 编译单个 js 模块 -> .js.bin。必须在文件所在目录、用相对文件名。"""
    d = os.path.dirname(js_path)
    name = os.path.basename(js_path)
    cfile = os.path.join(d, name + '.c')
    cname = 'qjsc_' + re.sub(r'[^A-Za-z0-9_]', '_', name)

    r = subprocess.run([QJSC, '-m', '-N', cname, '-o', cfile, '-c', name],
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

    cert = {k: {'size': len(v), 'md5': hashlib.md5(v).hexdigest()}
            for k, v in files.items()}
    manifest = {
        'appName': APPNAME,
        'version': VERSION,
        'appid': APPID,
        'icon': '',
        'quickjs': {'version': '20200705', 'bigNum': False},
        'props': {},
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


def install_and_run(amr):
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
    cmd = ('LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs '
           '/usr/bin/miniapp_cli uninstall %s; '
           'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs '
           '/usr/bin/miniapp_cli install /tmp/deploy.amr; '
           'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs '
           '/usr/bin/miniapp_cli start %s index') % (APPID, APPID)
    subprocess.run(run + ['sh', '-c', cmd], check=True)


def main():
    amr = build()
    if '--install' in sys.argv:
        install_and_run(amr)
    if '--vm' in sys.argv:
        install_and_run_vm(amr)


if __name__ == '__main__':
    main()
