# -*- coding: utf-8 -*-
"""确认 jsfm-nvue.js:368 的 TypeError 是否为框架通用噪声：
   1) 全日志里其它 app 的 onCreateFinish 后是否也有同样错误
   2) 设备上是否有可读的 jsfm-nvue.js 源码，看第 368 行
"""
import subprocess
adb = r'E:\A DL\adb.exe'
LOG = '/userdata/applog/DictPen_20261114_200105.log'
def sh(cmd, timeout=120):
    return subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=timeout).stdout.decode('utf-8', 'replace')

print('=== 1) 全日志中 onCreateFinish / jsfm-nvue.js:368 / loadPage 的所有出现 ===')
out = sh('grep -n -E "onCreateFinish|jsfm-nvue.js:368|at loadPage|appCreated" ' + LOG)
lines = out.splitlines()
for l in lines[-60:]:
    print('   ', l[:220])

print('\n=== 2) 设备上 jsfm-nvue.js 相关文件 ===')
print(sh('ls -la /etc/miniapp/resources/framework/ 2>&1'))
print(sh('find /etc/miniapp -name "jsfm-nvue*" 2>&1'))
