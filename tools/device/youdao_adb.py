#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
有道词典笔 ADB 工具（S6P / CVI，Buildroot 系统）

设备特点（2026-11 实机核对）
------------------------------
- 运行时 QuickJS + **Buildroot**，不是 Android：没有 getprop/adb 常用命令
- `adb devices` 里显示的 model/device 是伪造的占位（Nexus_4 / mako），别当真
- 首次使用必须先认证：`adb shell auth` 会出 "password:" 提示，输入 125493 后回 success
- 认证成功后设备端会记住，后续 `adb shell xxx` 直接可用（root）
- 设备上的认证持久化由 /userdisk/adb_persist/boot.sh 完成（YoudaoPenToolbox 留下的）

用法
----
    python youdao_adb.py auth                 # 执行一次认证（设备重启后需重做）
    python youdao_adb.py devices              # 列设备
    python youdao_adb.py sh "<命令>"          # 执行 shell 命令（自动补认证检查）
    python youdao_adb.py info                 # 设备信息汇总
    python youdao_adb.py ls <远程目录>
    python youdao_adb.py push <本地> <远程>
    python youdao_adb.py pull <远程> <本地>
    python youdao_adb.py install <本地.amr>   # 推送到 /tmp 并安装
    python youdao_adb.py apps                 # 列出已安装小程序
    python youdao_adb.py capture <本地.png>   # 截屏
"""
import os
import subprocess
import sys
import time

# ---- 配置（可用环境变量覆盖）----
ADB = os.environ.get('ADB_PATH', r'E:\A DL\adb.exe')
PASSWORD = os.environ.get('PEN_PASSWORD', '125493')
MINIAPP_LIBS = '/oem/YoudaoDictPen/output/libs'


def adb(*args, timeout=60, check=False, quiet=False):
    """执行 adb 命令，返回 (returncode, stdout+stderr)。"""
    if not os.path.exists(ADB):
        raise SystemExit('找不到 adb: %s（用 ADB_PATH 环境变量指定）' % ADB)
    p = subprocess.run([ADB, *args], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=timeout)
    out = (p.stdout or '') + (p.stderr or '')
    if check and p.returncode != 0:
        raise SystemExit('adb %s 失败:\n%s' % (' '.join(args), out))
    if not quiet:
        pass
    return p.returncode, out


def device_serial():
    rc, out = adb('devices')
    for line in out.splitlines():
        line = line.strip()
        if line and '\tdevice' in line:
            return line.split('\t')[0]
    return None


def is_authenticated(serial):
    """认证过的设备能直接执行 shell 命令。"""
    rc, out = adb('-s', serial, 'shell', 'echo', '__OK__')
    return '__OK__' in out and 'login with' not in out


def authenticate(serial):
    """向 `adb shell auth` 的 password 提示输入密码。"""
    p = subprocess.Popen(
        [ADB, '-s', serial, 'shell', 'auth'],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, encoding='utf-8', errors='replace',
    )
    time.sleep(1.0)
    try:
        p.stdin.write(PASSWORD + '\n')
        p.stdin.flush()
    except Exception as e:
        print('写入密码失败: %s' % e)
    time.sleep(1.2)
    try:
        out = p.stdout.read(2000)
    except Exception:
        out = ''
    p.terminate()
    ok = 'success' in (out or '').lower()
    print(out.strip())
    return ok


def ensure(serial=None):
    """确保有设备且已认证，返回 serial。"""
    serial = serial or device_serial()
    if not serial:
        raise SystemExit('没有检测到设备。请确认：\n'
                         '  1) 数据线已连接（设备需处于带 ADB 接口的模式）\n'
                         '  2) adb devices 能看到一行 device')
    if not is_authenticated(serial):
        print('[!] 设备需要认证，正在输入密码 %s ...' % PASSWORD)
        if not authenticate(serial):
            raise SystemExit('认证失败')
        print('[ok] 认证成功')
    return serial


def sh(serial, cmd, timeout=60):
    rc, out = adb('-s', serial, 'shell', cmd, timeout=timeout)
    return out


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1

    action = sys.argv[1]

    if action == 'devices':
        rc, out = adb('devices', '-l')
        print(out)
        return 0

    serial = device_serial()
    if not serial:
        print('未检测到设备')
        return 1

    if action == 'auth':
        return 0 if authenticate(serial) else 1

    serial = ensure(serial)

    if action == 'sh':
        if len(sys.argv) < 3:
            print('请给出要执行的命令')
            return 1
        print(sh(serial, sys.argv[2]))
        return 0

    if action == 'info':
        print('=== 设备 ===')
        print('serial: %s' % serial)
        print('\n=== 内核 ===')
        print(sh(serial, 'uname -a'))
        print('=== 系统 ===')
        print(sh(serial, 'cat /etc/os-release'))
        print('=== CPU ===')
        print(sh(serial, 'grep -E "Hardware|Revision|model name" /proc/cpuinfo'))
        print('=== 存储 ===')
        print(sh(serial, 'df -h / /userdata /userdisk'))
        return 0

    if action == 'ls':
        print(sh(serial, 'ls -l %s' % (sys.argv[2] if len(sys.argv) > 2 else '/')))
        return 0

    if action == 'push':
        if len(sys.argv) < 4:
            print('用法: push <本地> <远程>')
            return 1
        print(adb('push', sys.argv[2], sys.argv[3], timeout=300)[1])
        return 0

    if action == 'pull':
        if len(sys.argv) < 4:
            print('用法: pull <远程> <本地>')
            return 1
        print(adb('pull', sys.argv[2], sys.argv[3], timeout=300)[1])
        return 0

    if action == 'install':
        if len(sys.argv) < 3:
            print('用法: install <本地.amr>')
            return 1
        amr = sys.argv[2]
        if not os.path.exists(amr):
            print('文件不存在: %s' % amr)
            return 1
        print('[1/2] 推送 ...')
        print(adb('push', amr, '/tmp/tool_install.amr', timeout=300)[1].strip())
        print('[2/2] 安装 ...')
        out = adb('-s', serial, 'shell',
                  'LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli install /tmp/tool_install.amr' % MINIAPP_LIBS,
                  timeout=180)[1]
        print(out.strip())
        return 0 if 'success' in out.lower() else 1

    if action == 'apps':
        print(sh(serial, 'ls -1 /userdisk/secondary/miniapp/data/mini_app/pkg/'))
        return 0

    if action == 'capture':
        dst = sys.argv[2] if len(sys.argv) > 2 else 'screen.png'
        sh(serial, '/usr/bin/miniapp_cli capture /tmp/_cap.png')
        print(adb('pull', '/tmp/_cap.png', dst, timeout=120)[1].strip())
        return 0

    print('未知操作: %s' % action)
    return 1


if __name__ == '__main__':
    sys.exit(main())
