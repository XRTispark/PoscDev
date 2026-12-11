import subprocess, re
adb = r'E:\A DL\adb.exe'
def sh(cmd, timeout=90):
    p = subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=timeout)
    return p.stdout.decode('utf-8', errors='replace')

print('===== A) 日志里所有 appCreated / stat failed / TypeError / jsfm file failed =====')
t = sh("grep -nE 'appCreated|stat failed|TypeError|read jsfm file failed|bytecode|launchApp|loadPage|app.js.bin' /userdata/applog/DictPen_20261114_200105.log | tail -120")
print(t)

print()
print('===== B) 元宝(8001749644971193) app.js 头部 120 行 =====')
BASE='/userdisk/secondary/miniapp/data/mini_app/pkg'
print(sh('head -120 %s/8001749644971193/a/app.js' % BASE)[:6000])

print()
print('===== C) 元宝 index.js 头部 40 行 =====')
print(sh('head -40 %s/8001749644971193/a/index.js' % BASE)[:3000])
