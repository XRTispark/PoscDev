# -*- coding: utf-8 -*-
"""检查 F 版 globalModule 是否可实例化（系统中文 IME 能否用）。
   不依赖交互：在日志里找 getGM / ime / global 相关错误，并看 F 的
   app.js 里 getGM 的实现是否只依赖静态 globalModule。
   另外：把设备上的 jsfm-nvue.js.bin 拉下来看 368 行附近（字节码，可能读不了）。
"""
import subprocess, os
adb = r'E:\A DL\adb.exe'
HERE = os.path.dirname(os.path.abspath(__file__))
LOG = '/userdata/applog/DictPen_20261114_200105.log'
def sh(cmd, timeout=120):
    return subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=timeout).stdout.decode('utf-8', 'replace')

# 找 F 启动后是否有 ime / globalModule 相关报错
out = sh('grep -n -i -E "ime |ime$|textEdit|globalModule|getGM|ZhCN|startTextEdit|not a function" ' + LOG)
print('=== ime/global/typeerror 相关全部行（尾部 40）===')
for l in out.splitlines()[-40:]:
    print('   ', l[:240])

# 拉框架字节码（尝试看是否有可读字符串指示 368 行是什么）
p = os.path.join(HERE, 'jsfm-nvue.js.bin')
subprocess.run([adb, 'pull', '/etc/miniapp/resources/framework/jsfm-nvue.js.bin', p],
               capture_output=True, timeout=60)
print('\njsfm-nvue.js.bin pulled:', os.path.getsize(p) if os.path.exists(p) else 'FAIL')
