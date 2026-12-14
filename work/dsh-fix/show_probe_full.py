# -*- coding: utf-8 -*-
"""打印 F 与 C 启动后完整的 [dshpen] 探测 行（不截断），确认 global/IME 状态。"""
import subprocess
adb = r'E:\A DL\adb.exe'
LOG = '/userdata/applog/DictPen_20261114_200105.log'
def sh(cmd):
    return subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=120).stdout.decode('utf-8','replace')
out = sh('grep -n "探测" ' + LOG).splitlines()
for l in out:
    # 完整打印，adb 输出行本身可能被日志系统换行，但 grep 给的是单行
    print(l)
    print()
