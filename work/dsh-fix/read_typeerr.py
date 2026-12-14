# -*- coding: utf-8 -*-
"""抓 F 启动日志里 TypeError 的完整堆栈上下文。"""
import subprocess, re
adb = r'E:\A DL\adb.exe'
LOG = '/userdata/applog/DictPen_20261114_200105.log'
def sh(cmd):
    return subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=120).stdout.decode('utf-8', 'replace')
out = sh('tail -c 30000 ' + LOG).splitlines()
for i, l in enumerate(out):
    if 'TypeError: not a function' in l or 'jsfm-nvue.js:368' in l:
        print('---- context @%d ----' % i)
        for x in out[max(0, i-3):i+8]:
            print('   ', x[:300])
