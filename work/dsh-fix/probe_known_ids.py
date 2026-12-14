# -*- coding: utf-8 -*-
"""直接探已知 appid 目录 + 全盘找含 笔上DSH 的 manifest。"""
import subprocess
ADB = r'E:\A DL\adb.exe'
PKG_ROOT = '/userdisk/secondary/miniapp/data/mini_app/pkg'
KNOWN = ['8001891010070002','8001891010070091','8001891010070092',
         '8001891010070093','8001891010070094']

def sh(cmd, timeout=120):
    p = subprocess.run([ADB, 'shell', cmd], capture_output=True, timeout=timeout)
    return p.stdout

def main():
    # 1) 已知 appid 是否存在，各自 a/ 内容
    for a in KNOWN:
        o = sh('ls -la %s/%s/a/ 2>&1' % (PKG_ROOT, a))
        print('\n=== appid %s ===' % a)
        print(o.decode('utf-8', 'replace').strip()[:800])
        m = sh('cat %s/%s/a/manifest.json 2>&1' % (PKG_ROOT, a))
        print('  manifest 原始(前600):', repr(m[:600]))

    # 2) 全盘 grep 含 "笔上DSH" 或 "DSH" 的 manifest.json（设备 grep 支持字节匹配）
    print('\n=== grep -rl DSH 的 manifest.json ===')
    o = sh('grep -rl "DSH" %s/*/a/manifest.json 2>/dev/null' % PKG_ROOT)
    print(o.decode('utf-8', 'replace').strip())
    print('\n=== grep -rl 笔上 的 manifest.json (utf8 byte via $) ===')
    o = sh("grep -rl '笔上' %s/*/a/manifest.json 2>/dev/null" % PKG_ROOT)
    print(o.decode('utf-8', 'replace').strip())

    # 3) 列出所有 manifest 里 appName 字段（可能编码/字段名不同）
    print('\n=== 所有 appName 行(前40) ===')
    o = sh('grep -rh "appName" %s/*/a/manifest.json 2>/dev/null | head -n 60' % PKG_ROOT)
    print(o.decode('utf-8', 'replace').strip()[:3000])

if __name__ == '__main__':
    main()
