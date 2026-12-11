#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 JS 源码编译成设备可执行的 QuickJS 字节码（app.js.bin）。

原理
----
设备端 QuickJS 是定制分支：字节码首字节（BC_VERSION）必须是 1。
上游 qjsc（vendor/quickjs-win64）产出的是 2，设备会报
    SyntaxError: invalid version (2 expected=1)
仅把首字节改成 1 也不行——会报
    SyntaxError: invalid atom index (pos=...)

唯一可靠做法：**用设备自己的 libquickjs.so 编译**。
仓库里已有可用的 ARM32 编译器官译 qjsc_mod
（projects/browser-miniapp/tools/qjsc_mod，5.8KB，源码 qjsc_mod.c）。
把它推到设备执行，产物天然就是 tag=0x01。

用法
----
    python projects/cvi_port_device/compile_qjs.py <源.js> <输出.bin>

依赖
----
    adb（默认 E:\\A DL\\adb.exe，可用 ADB_PATH 覆盖）
    设备已认证：adb shell auth
"""
import os
import subprocess
import sys
import tempfile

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
QJSC_MOD = os.path.join(ROOT, 'projects', 'browser-miniapp', 'tools', 'qjsc_mod')
ADB = os.environ.get('ADB_PATH', r'E:\A DL\adb.exe')
LIBS_PATH = '/oem/YoudaoDictPen/output/libs'
DEVICE_QJSC = '/tmp/qjsc_cvi'


def adb(*args, timeout=180):
    p = subprocess.run([ADB] + list(args), capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=timeout)
    return p.returncode, (p.stdout or '') + (p.stderr or '')


def ensure_device():
    if not os.path.exists(ADB):
        raise SystemExit('找不到 adb: %s（用 ADB_PATH 环境变量指定）' % ADB)
    rc, out = adb('shell', 'echo __OK__', timeout=30)
    if '__OK__' not in out:
        raise SystemExit('设备未就绪或未认证。\n请先：adb shell auth\n输出：%s' % out.strip()[:300])
    if not os.path.exists(QJSC_MOD):
        raise SystemExit('缺少设备端编译器: %s' % QJSC_MOD)


def push_qjsc():
    rc, out = adb('push', QJSC_MOD, DEVICE_QJSC, timeout=120)
    adb('shell', 'chmod +x ' + DEVICE_QJSC, timeout=30)
    return out


def compile_on_device(src_path, modname='app.js'):
    """在设备上编译，返回字节码。modname 决定模块名（含 .js）。"""
    push_qjsc()

    # 文件名必须与模块名一致，否则 import 相对解析会失败
    remote_src = '/tmp/' + modname
    rc, out = adb('push', src_path, remote_src, timeout=120)
    if rc != 0:
        raise SystemExit('推送源码失败:\n' + out)

    cmd = ('cd /tmp && LD_LIBRARY_PATH=/usr/lib:%s ./qjsc_cvi %s /tmp/bc_out.bin %s'
           % (LIBS_PATH, remote_src, modname))
    rc, out = adb('shell', cmd, timeout=180)
    if 'saved:' not in out:
        raise SystemExit('设备端编译失败:\n' + out.strip()[:1500])

    fd, local = tempfile.mkstemp(suffix='.bin')
    os.close(fd)
    try:
        rc, out2 = adb('pull', '/tmp/bc_out.bin', local, timeout=120)
        with open(local, 'rb') as f:
            return f.read()
    finally:
        try:
            os.remove(local)
        except OSError:
            pass


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    src_path, out_path = sys.argv[1], sys.argv[2]

    with open(src_path, encoding='utf-8') as f:
        source = f.read()
    print('源文件 : %s (%d 字符)' % (src_path, len(source)))

    ensure_device()
    bc = compile_on_device(src_path, 'app.js')

    if not bc:
        raise SystemExit('字节码为空')
    print('字节码 : %d bytes, tag=0x%02x' % (len(bc), bc[0]))
    if bc[0] != 0x01:
        raise SystemExit('tag 不是 0x01（设备会拒绝）：0x%02x' % bc[0])

    with open(out_path, 'wb') as f:
        f.write(bc)
    print('已写出 : %s' % out_path)
    print('前 8 字节: %s' % bc[:8].hex(' '))
    return 0


if __name__ == '__main__':
    sys.exit(main())
