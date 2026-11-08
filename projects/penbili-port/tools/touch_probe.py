#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
在设备上注入触摸事件（通过 /dev/input/event2）。

设备屏幕逻辑尺寸 560x170（fb 实际 172x1120 是旋转存储），
触摸坐标通常对应屏幕逻辑坐标。

用法：
  touch.py tap <x> <y>
  touch.py swipe <x1> <y1> <x2> <y2> [ms]
"""
import struct
import sys
import time
import subprocess

ADB = r'E:\A DL\adb.exe'


def push_and_run(script_body):
    """在设备上用 python？设备没有 python，改用 C 程序或 shell。
    这里改为：用 sendevent 逐条发送（busybox 有 sendevent 吗？先探测）。"""
    pass


def sh(cmd, t=60):
    p = subprocess.run([ADB, 'shell', cmd], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=t)
    return (p.stdout or '') + (p.stderr or '')


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1

    # 探测可用工具
    print('=== 工具探测 ===')
    for tool in ('sendevent', 'getevent', 'input', 'toybox'):
        out = sh('which %s 2>/dev/null || echo NOTFOUND' % tool).strip()
        print('  %-10s %s' % (tool, out))

    print()
    print('=== 触摸设备轴范围 ===')
    print(sh('ls /sys/class/input/event2/device/capabilities/ 2>/dev/null; '
             'cat /sys/class/input/event2/device/capabilities/abs 2>/dev/null'))

    return 0


if __name__ == '__main__':
    sys.exit(main())
