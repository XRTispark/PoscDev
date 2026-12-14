# -*- coding: utf-8 -*-
"""取完整的 [dshpen] 探测 行 + 检查框架里 useDefaultBasePageClass / jsfm:368 附近。"""
import subprocess, re
adb = r'E:\A DL\adb.exe'
LOG = '/userdata/applog/DictPen_20261114_200105.log'
p = subprocess.run([adb, 'shell', 'cat ' + LOG], capture_output=True, timeout=120)
t = p.stdout.decode('utf-8', errors='replace')
lines = t.splitlines()
print('===== 20:57 之后所有 [dshpen] 行（完整）=====')
for i, l in enumerate(lines):
    if 'dshpen' in l and re.search(r'20:5[7-9]|21:', l):
        print(i, l)
print()
print('===== 20:57 之后所有行（完整，含 jsapi 详情）=====')
for i, l in enumerate(lines):
    if re.search(r'20:57:0[01]', l):
        print(i, l[:1000])
