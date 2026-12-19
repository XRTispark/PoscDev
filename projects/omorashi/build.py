# -*- coding: utf-8 -*-
"""omorashi.org 词典笔客户端 构建脚本（基于 randompic/build.py 实测链）。

用法（Windows / Linux 通用）:
    python build.py                # 编译 + 打包
    python build.py --release      # 编译 + 打包 + 校验 + 产出到 releases/apps/
    python build.py --install      # 编译 + 打包 + adb 安装 + 启动（真机 S6P）
    python build.py --release --install   # 出正式包并装到真机
    python build.py --vm           # 编译 + 打包 + 通过 dictpen-vm 的 dpctl 部署到本地 VM

Windows 默认用项目内 qjsc20200705.exe + 仓库 work/loli_ref/libjsapi_bridge.so；
Linux 默认用仓库 vendor 里的 Linux 版 qjsc + 同一个 bridge。
可用环境变量 QJSC / ADB / BRIDGE_SO 覆盖。
"""
import os
import sys
import json
import shutil
import zipfile
import hashlib
import struct
import subprocess
import re

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(ROOT))


def find_qjsc():
    if os.environ.get('QJSC'):
        return os.environ['QJSC']
    if os.name == 'nt':
        cands = [os.path.join(ROOT, 'qjsc20200705.exe')]
    else:
        cands = [os.path.join(REPO, 'vendor', 'aiot-vue-cli', 'cli-libs', 'aiot-qjsc-tool',
                              'assets', 'bin', 'linux', 'qjsc20200705')]
    for c in cands:
        if os.path.exists(c):
            return c
    raise SystemExit('找不到 qjsc（%s）。可用环境变量 QJSC 指定编译器路径。' % cands[0])


def find_adb():
    if os.environ.get('ADB'):
        return os.environ['ADB']
    w = shutil.which('adb')
    if w:
        return w
    if os.name == 'nt':
        return r'E:\A DL\adb.exe'
    return 'adb'


QJSC = find_qjsc()
ADB = find_adb()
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
# 包内必须带这个 32 位 ARM .so，且 qjsc 用 -M bridge 编译，缺一不可。
SO_KEY = 'libs/libjsapi_bridge.so'


def find_bridge_so():
    cands = []
    if os.environ.get('BRIDGE_SO'):
        cands.append(os.environ['BRIDGE_SO'])
    cands.append(os.path.join(REPO, 'work', 'loli_ref', 'libjsapi_bridge.so'))
    if os.name == 'nt':
        cands.append(r'E:\A CODING\LoliCVi\work\loli_ref\libjsapi_bridge.so')
    for c in cands:
        if os.path.exists(c):
            return c
    return None


SO_SRC = find_bridge_so()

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
    if not SO_SRC:
        raise SystemExit('找不到 libjsapi_bridge.so（work/loli_ref/ 下）。'
                         'omorashi 依赖 bridge（保存/播放/下载），缺了不能发包；'
                         '也可用环境变量 BRIDGE_SO 指定。')
    print('编译器: %s' % QJSC)
    print('编译模块:')
    files = {}
    for bin_name, src in MODULES:
        files[bin_name] = compile_module(src, os.path.join(ROOT, bin_name))

    with open(SO_SRC, 'rb') as f:
        files[SO_KEY] = f.read()
    print('  %-20s %6d B (bridge: %s)' % (SO_KEY, len(files[SO_KEY]), SO_SRC))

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
    if not (os.path.exists(ADB) or shutil.which(ADB)):
        raise SystemExit('找不到 adb（%s）。可用环境变量 ADB 指定，或把 adb 加进 PATH。' % ADB)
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


def verify_amr(amr):
    """发布前自检：条目齐全、cert 一致、字节码版本、ARM32 bridge、桌面 props。"""
    need = ['manifest.json', 'app.js.bin', 'index.js.bin', SO_KEY]
    with zipfile.ZipFile(amr) as z:
        names = z.namelist()
        miss = [n for n in need if n not in names]
        if miss:
            raise SystemExit('校验失败，缺条目: %s' % miss)
        m = json.loads(z.read('manifest.json').decode('utf-8'))
        if m.get('appid') != APPID or m.get('appName') != APPNAME:
            raise SystemExit('校验失败，manifest appid/appName 不对')
        cert = m.get('cert') or {}
        for name in need[1:]:
            data = z.read(name)
            c = cert.get(name) or {}
            if c.get('size') != len(data) or c.get('md5') != hashlib.md5(data).hexdigest():
                raise SystemExit('校验失败，cert 不匹配: %s' % name)
            if name.endswith('.bin') and data[:1] != b'\x01':
                raise SystemExit('校验失败，%s 不是 tag=0x01 字节码' % name)
        desk = (m.get('props') or {}).get('addDesktop') or {}
        if len(desk) < 30:
            raise SystemExit('校验失败，props.addDesktop 不完整（桌面点击会黑屏）')
        so = z.read(SO_KEY)
        if so[:4] != b'\x7fELF' or so[4] != 1 or struct.unpack_from('<H', so, 18)[0] != 40:
            raise SystemExit('校验失败，bridge 不是 32 位 ARM ELF（S6P 加载不了）')
        for sym in (b'openSystemVideo', b'downloadFile'):
            if sym not in so:
                raise SystemExit('校验失败，bridge 里没有 %s' % sym.decode())
    print('校验通过：cert / tag=0x01 / ARM32 bridge / props 正常')
    return m


def publish_release(amr):
    """复制到 releases/apps/（与 browser-miniapp 同目录），并打印 md5/sha256。"""
    rel_dir = os.path.join(REPO, 'releases', 'apps')
    os.makedirs(rel_dir, exist_ok=True)
    dst = os.path.join(rel_dir, os.path.basename(amr))
    shutil.copyfile(amr, dst)
    data = open(dst, 'rb').read()
    print('\nRelease: %s (%d B)' % (dst, len(data)))
    print('  md5    %s' % hashlib.md5(data).hexdigest())
    print('  sha256 %s' % hashlib.sha256(data).hexdigest())
    return dst


def main():
    if '-h' in sys.argv or '--help' in sys.argv:
        print(__doc__)
        return
    amr = build()
    verify_amr(amr)
    if '--release' in sys.argv:
        publish_release(amr)
    if '--install' in sys.argv:
        install_and_run(amr)
    if '--vm' in sys.argv:
        install_and_run_vm(amr)


if __name__ == '__main__':
    main()
