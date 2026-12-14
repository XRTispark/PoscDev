# -*- coding: utf-8 -*-
"""确认 20:01:15 的 TypeError（早于 DSH 首次 20:23 启动）的归属与堆栈。"""
import subprocess
adb = r'E:\A DL\adb.exe'
LOG = '/userdata/applog/DictPen_20261114_200105.log'
def sh(cmd):
    return subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=120).stdout.decode('utf-8','replace')
# 用 sed 精确定位 2030-2042 行
print(sh('sed -n "2028,2045p" ' + LOG))
print('=== 该时段 appCreated ===')
print(sh('grep -n "appCreated" ' + LOG + ' | head -20'))
