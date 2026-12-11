#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建「设备端 amr 移植工具」

关键结论（全部真机实测，2026-11-14 定稿）
------------------------------------------
1. app.js.bin 必须是 QuickJS 字节码，首字节（BC_VERSION）= 1
2. 编译器用 vendor/aiot-qjsc/qjsc20200705.exe —— 官方版本，直接产 ver=1
   （旧方案「设备端 qjsc_mod」已废弃，本地编译更快更稳）
3. **拿原生模块的唯一正确写法**：
       源码： import bridge from 'bridge'
       编译： qjsc -M bridge ...
   依据 aiot-vue-cli/cli-libs/aiot-qjsc-tool/libs/qjsc.js:
       cfg.internal.forEach(item => { args.unshift(item); args.unshift('-M') })
   -M 让 bridge 成为 external 依赖（原子表出现 bridge），框架加载时注入真实模块
   不带 -M 会报 could not load module filename 'bridge'
4. 只有直接用 bridge 的模块需要 -M（本项目仅 runtime.js）
5. 一个 .c 文件可能含多个数组（依赖模块各一个），必须按 -N <cname> 精确提取
6. 模块名用相对名（cd 到目录后用文件名调用），产出原子表 [0] = 'xxx.js'

用法
----
    python projects/cvi_port_device/build.py
    python projects/cvi_port_device/build.py --install
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
import zipfile
import zlib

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

APP_NAME = 'amr移植'
APP_ID = '8001793132491307'
VERSION = '4.1.0'
ICON_NAME = 'ios_icon.png'
DEFAULT_SO = os.path.join(ROOT, 'libs', 'installed_cvi_spell.so')
OUT_AMR = os.path.join(HERE, 'cvi_port_device.%s.amr' % VERSION)

QJSC_DIR = os.path.join(ROOT, 'vendor', 'aiot-qjsc')
QJSC = os.path.join(QJSC_DIR, 'qjsc20200705.exe')
ADB = os.environ.get('ADB_PATH', r'E:\A DL\adb.exe')
LIBS_PATH = '/oem/YoudaoDictPen/output/libs'

# 包内模块名 -> (源文件, 需要的 external 模块)
# 只有 runtime.js 真正 import bridge；但其它模块 import runtime.js 时，
# 编译器会递归解析 runtime 的依赖，所以 **每个模块都要带 -M bridge**。
ALL_EXTERNALS = ['bridge']

MODULES = [
    ('runtime.js', 'runtime.js', ALL_EXTERNALS),
    ('base-page.js', 'base_page_es5.js', ALL_EXTERNALS),
    ('zip-writer.js', 'zip_writer.js', ALL_EXTERNALS),
    ('libs.js', 'libs.js', ALL_EXTERNALS),
    ('port-core.js', 'port_core.js', ALL_EXTERNALS),
    ('index.js', 'index_page.js', ALL_EXTERNALS),
    ('app.js', 'app_entry_es5.js', ALL_EXTERNALS),
]

ENV = dict(os.environ)
ENV['PATH'] = QJSC_DIR + os.pathsep + ENV.get('PATH', '')


def md5(data):
    return hashlib.md5(data).hexdigest()


def read_text(p):
    with open(p, encoding='utf-8') as f:
        return f.read()


def read_bytes(p):
    with open(p, 'rb') as f:
        return f.read()


def make_icon():
    return (b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
            b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xff\xff?'
            b'\x00\x05\xfe\x02\xfe\xa3\x00\x00\x00\x00IEND\xaeB`\x82')


def so_checksums(path):
    data = read_bytes(path)
    return {'size': len(data), 'crc32': zlib.crc32(data) & 0xFFFFFFFF, 'md5': md5(data)}


# ---------------------------------------------------------------- 编译

def compile_module(modname, source, internals=(), dep_sources=None):
    """用 aiot-qjsc 编译单个模块，返回字节码。

    modname     : 包内文件名（如 runtime.js），决定产出原子表 [0]
    internals   : external 模块名列表（会加 -M），如 ['bridge']
    dep_sources : {相对路径: 源码}，同目录放好供 import 解析
    """
    work = tempfile.mkdtemp(prefix='qjsc_')
    try:
        # 依赖文件先落地（文件名必须与 import 中的名字一致）
        for rel, content in (dep_sources or {}).items():
            p = os.path.join(work, rel)
            d = os.path.dirname(p)
            if d:
                os.makedirs(d, exist_ok=True)
            with open(p, 'w', encoding='utf-8', newline='\n') as f:
                f.write(content)

        with open(os.path.join(work, modname), 'w', encoding='utf-8', newline='\n') as f:
            f.write(source)

        cname = 'qjsc_cv_' + uuid.uuid4().hex[:10]
        args = ['-N', cname, '-o', modname + '.c', '-c', '-m', modname]
        for it in internals:
            args = ['-M', it] + args

        r = subprocess.run([QJSC] + args, cwd=work, capture_output=True, text=True,
                           encoding='utf-8', errors='replace', env=ENV, timeout=180)
        if r.returncode != 0:
            msg = (r.stderr or r.stdout or '').strip()
            raise SystemExit('%s 编译失败:\n%s' % (modname, msg[:800]))

        cpath = os.path.join(work, modname + '.c')
        if not os.path.exists(cpath):
            raise SystemExit('%s 未产出 .c 文件' % modname)
        txt = read_text(cpath)

        # 按 cname 精确提取（一个 c 文件可能含多个数组）
        pat = re.compile(r'const uint8_t\s+' + re.escape(cname) +
                         r'\[\d+\]\s*=\s*\{(.*?)\}', re.S)
        m = pat.search(txt)
        if not m:
            raise SystemExit('%s 的 .c 中找不到 %s 数组' % (modname, cname))
        bc = bytes(int(x, 0) for x in re.findall(r'0x[0-9a-fA-F]+', m.group(1)))
        if not bc:
            raise SystemExit('%s 字节码为空' % modname)
        if bc[0] != 1:
            raise SystemExit('%s 的 BC_VERSION 不是 1（实际 %d）' % (modname, bc[0]))
        return bc
    finally:
        shutil.rmtree(work, ignore_errors=True)


def check_atoms(bc, modname, expect_external=None):
    """解析原子表头部，校验模块名与 external 依赖。"""
    def uleb(d, i):
        n = 0
        s = 0
        while True:
            x = d[i]
            i += 1
            n |= (x & 0x7F) << s
            if not x & 0x80:
                break
            s += 7
        return n, i

    i = 1
    cnt, i = uleb(bc, i)
    atoms = []
    for _ in range(min(6, cnt)):
        ln, i = uleb(bc, i)
        nb = ln // 2
        if nb <= 0 or i + nb > len(bc):
            break
        atoms.append(bc[i:i + nb].decode('utf-8', 'replace'))
        i += nb
    ok_name = bool(atoms) and atoms[0] == modname
    ok_ext = True
    if expect_external:
        ok_ext = all(e in atoms for e in expect_external)
    return ok_name, ok_ext, atoms


# ---------------------------------------------------------------- 主流程

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--so', default=DEFAULT_SO)
    ap.add_argument('--install', action='store_true', help='构建后自动安装到设备')
    args = ap.parse_args()

    so_path = args.so if os.path.isabs(args.so) else os.path.join(ROOT, args.so)
    if not os.path.exists(so_path):
        raise SystemExit('找不到原生库: %s' % so_path)
    if not os.path.exists(QJSC):
        raise SystemExit('找不到 aiot-qjsc: %s' % QJSC)

    print('=' * 64)
    print('构建 %s v%s' % (APP_NAME, VERSION))
    print('编译器: %s' % os.path.basename(QJSC))
    print('=' * 64)

    # 预置 CVI 库校验值（设备端免扫描 9.4MB 算 CRC）
    so_table = {}
    so_table[os.path.basename(so_path)] = so_checksums(so_path)
    for extra in ('installed_cvi_original.so', 'installed_cvi_spell.so'):
        ep = os.path.join(ROOT, 'libs', extra)
        if os.path.exists(ep):
            so_table[extra] = so_checksums(ep)
    print('预置校验值: %d 个库' % len(so_table))

    # 读源码
    sources = {}
    for modname, local, internals in MODULES:
        p = os.path.join(SRC, local)
        if not os.path.isfile(p):
            raise SystemExit('缺少源文件: %s' % p)
        sources[modname] = read_text(p)

    # 给 runtime 注入预置表（放在 import 之后、代码之前）
    table_js = ('\n// 预置的 CVI 库校验值（由 build.py 注入）\n'
                'var __CVI_LIB_TABLE__ = %s;\n'
                % json.dumps(so_table, ensure_ascii=False, indent=2))
    rt = sources['runtime.js']
    idx = rt.find('\n', rt.find("from 'bridge'"))
    sources['runtime.js'] = rt[:idx + 1] + table_js + rt[idx + 1:]

    # port_core 需要访问预置表
    sources['port-core.js'] = sources['port-core.js'].replace(
        "var CVI_LIB_TABLE = (typeof __CVI_LIB_TABLE__ !== 'undefined') ? __CVI_LIB_TABLE__ : {};",
        "import { CVI_LIB_TABLE } from './runtime.js';")

    print('\n编译模块:')
    files = {}
    for modname, local, internals in MODULES:
        # 依赖：把所有其它模块以它们的包内名提供（供 import 解析）
        deps = {n: sources[n] for n in sources if n != modname}
        bc = compile_module(modname, sources[modname], internals, deps)
        # 只有真正 import bridge 的模块才校验 external 原子
        direct_dep = "from 'bridge'" in sources[modname]
        ok_name, ok_ext, atoms = check_atoms(
            bc, modname, internals if direct_dep else None)
        flag = ''
        if not ok_name:
            flag += ' [模块名异常]'
        if direct_dep and not ok_ext:
            flag += ' [external 缺失]'
        print('  %-16s %7d B  tag=0x%02x%s' % (modname + '.bin', len(bc), bc[0], flag))
        print('       atoms: %s' % atoms)
        files[modname + '.bin'] = bc

    # 图标 + 原生库
    icon = make_icon()
    so = read_bytes(so_path)
    files[ICON_NAME] = icon
    files['libs/libjsapi_bridge.so'] = so

    # 注意（未验证，勿轻易打开）：
    # 曾尝试把 libs/cvi_spell.so、libs/cvi_orig.so 也打进包里当"自带库"兜底，
    # 但安装器会改写包内 .so（大小/md5 随机变化），打包后 libs.js 的 md5 白名单
    # 就匹配不上，等于白占 5.3MB。真机未验证非 bridge 名的 .so 是否也会被改写，
    # 因此目前的做法是：**只依赖设备上官方 CVI 包里的库**（见 src/libs.js 注释）。

    manifest = {
        'appName': APP_NAME,
        'version': VERSION,
        'appid': APP_ID,
        'icon': ICON_NAME,
        'quickjs': {'version': '20200705', 'bigNum': False},
        'props': {},
    }
    manifest['cert'] = {n: {'size': len(d), 'md5': md5(d)} for n, d in files.items()}
    files['manifest.json'] = json.dumps(manifest, indent=2,
                                        ensure_ascii=False).encode('utf-8')

    if os.path.exists(OUT_AMR):
        os.remove(OUT_AMR)
    with zipfile.ZipFile(OUT_AMR, 'w', zipfile.ZIP_DEFLATED) as z:
        for n in sorted(files):
            z.writestr(n, files[n])

    print('\n输出: %s  (%.2f MB)' % (OUT_AMR, os.path.getsize(OUT_AMR) / 1024 / 1024))
    with zipfile.ZipFile(OUT_AMR) as z:
        m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
        bad = []
        for f, c in m['cert'].items():
            if f not in z.namelist():
                bad.append(f + '(缺失)')
                continue
            d = z.read(f)
            if len(d) != c['size'] or md5(d) != c['md5']:
                bad.append(f)
        print('条目: %d  CRC: %s  cert: %s'
              % (len(z.namelist()), z.testzip() or 'OK',
                 '全部 %d 项通过' % len(m['cert']) if not bad else str(bad)))

    if args.install:
        print('\n安装到设备:')
        subprocess.run([ADB, 'shell', 'LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli uninstall %s'
                        % (LIBS_PATH, APP_ID)], capture_output=True)
        subprocess.run([ADB, 'push', OUT_AMR, '/tmp/cvi.amr'], capture_output=True)
        r = subprocess.run([ADB, 'shell', 'LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli install '
                                          '/tmp/cvi.amr' % LIBS_PATH],
                           capture_output=True, text=True, encoding='utf-8', errors='replace')
        print('  ' + (r.stdout or '').strip().replace('\n', ' ')[:120])

    return 0


if __name__ == '__main__':
    sys.exit(main())
