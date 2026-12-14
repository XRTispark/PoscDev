# -*- coding: utf-8 -*-
"""看同设备正常运行的元宝 app 如何使用 global 原生模块（佐证 F 的 -M global 路线）。"""
import subprocess, os
adb = r'E:\A DL\adb.exe'
def sh(cmd, timeout=60):
    return subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=timeout).stdout.decode('utf-8','replace')
base = '/userdisk/secondary/miniapp/data/mini_app/pkg/8001749644971193/a'
print('=== 元宝 app 文件列表 ===')
print(sh('ls %s' % base))
# 用 grep -rn 不带管道字符的多个独立调用，避免 shell 解析
for kw in ['globalModule', 'startTextEdit', 'textEditFinished', "from 'global'", "from \"global\""]:
    out = sh("grep -rn '%s' %s/*.js 2>/dev/null | head -20" % (kw, base))
    if out.strip():
        print('\n--- %s ---' % kw)
        print(out[:1500])
