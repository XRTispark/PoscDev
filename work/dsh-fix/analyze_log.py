# -*- coding: utf-8 -*-
"""全面分析设备日志：找 [dshpen] / 视图 / 探测 / 错误，判断哪个变体真正跑起来了。"""
import subprocess, re
adb = r'E:\A DL\adb.exe'
LOG = '/userdata/applog/DictPen_20261114_200105.log'
p = subprocess.run([adb, 'shell', 'cat ' + LOG], capture_output=True, timeout=120)
t = p.stdout.decode('utf-8', errors='replace')
lines = t.splitlines()
print('总行数', len(lines))

print('\n===== 所有 [dshpen] 行（app 自己的 console.error）=====')
for i, l in enumerate(lines):
    if 'dshpen' in l or 'DSHPEN' in l:
        print(i, l[:400])

print('\n===== 所有 视图[ / 探测 / 服务器地址 行 =====')
for i, l in enumerate(lines):
    if re.search(r'视图\[|探测 |服务器地址|缓存目录|screen ', l):
        print(i, l[:400])

print('\n===== 20:50 之后所有 ERROR / appCreated =====')
for i, l in enumerate(lines):
    if re.search(r'20:5[0-9]:|appCreated', l) and re.search(r'ERROR|appCreated|stat failed|TypeError|bytecode|read jsfm|fpath', l):
        print(i, l[:400])

print('\n===== 最后 60 行原文 =====')
for l in lines[-60:]:
    print(l[:300])
