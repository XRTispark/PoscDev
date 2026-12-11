# -*- coding: utf-8 -*-
"""复核（轻量版）：两个 packages.json 里 KEEP/GONE 计数 + 指定目录残留引用。"""
import subprocess
ADB = r'E:\A DL\adb.exe'
PKG = '/userdisk/secondary/miniapp/data/mini_app/pkg/packages.json'
PKG2 = '/userdata/miniapp/data/mini_app/pkg/packages.json'
KEEP = '8001891010070002'
GONE = ['8001891010070091', '8001891010070094']

def sh(cmd, timeout=60):
    p = subprocess.run([ADB, 'shell', cmd], capture_output=True, timeout=timeout)
    return p.stdout.decode('utf-8', 'replace')

def main():
    for path in (PKG, PKG2):
        txt = sh('cat %s 2>/dev/null' % path)
        print('\n=== %s (len=%d) ===' % (path, len(txt)))
        print('  KEEP %s : %d 次' % (KEEP, txt.count(KEEP)))
        for g in GONE:
            print('  GONE %s : %d 次' % (g, txt.count(g)))
        idx, n = 0, 0
        while True:
            i = txt.find(KEEP, idx)
            if i < 0: break
            n += 1
            print('  --- KEEP 第%d处: %s' % (n, txt[max(0,i-150):i+150].replace('\n',' ')))
            idx = i + 1
    print('\n=== 指定配置目录残留（0091/0094）===')
    for g in GONE:
        o = sh('grep -rl "%s" %s /userdata/miniapp/data/mini_app/pkg/ 2>/dev/null | head -n 20' % (g, PKG))
        lines = [x.strip() for x in o.splitlines() if x.strip()]
        print('  %s -> %d 文件 %s' % (g, len(lines), lines[:10]))
    txt = sh('cat %s 2>/dev/null' % PKG2)
    print('\n=== "appName": "笔上DSH" 在 %s 出现次数: %d (期望 1) ===' % (PKG2, txt.count('"appName": "笔上DSH"')))

if __name__ == '__main__':
    main()
