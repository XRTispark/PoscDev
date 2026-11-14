# -*- coding: utf-8 -*-
"""强制干净重装 F（uninstall→install→start），确保模块被重新求值，检查日志。"""
import subprocess, time, re, os
adb = r'E:\A DL\adb.exe'
HERE = os.path.dirname(os.path.abspath(__file__))
M = 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli'
LOG = '/userdata/applog/DictPen_20261114_200105.log'
APPID = '8001891010070094'
AMR = os.path.join(HERE, 'dsh_F_global.amr')

def sh(cmd, timeout=120):
    p = subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=timeout)
    return p.stdout.decode('utf-8', errors='replace')
def logsize():
    return int(re.sub(r'\D', '', sh('wc -c < ' + LOG).strip()) or 0)

def main():
    sh('%s uninstall %s 2>&1' % (M, APPID))
    time.sleep(0.5)
    subprocess.run([adb, 'push', AMR, '/tmp/dsh_F_global.amr'], capture_output=True, timeout=120)
    print('install:', sh('%s install /tmp/dsh_F_global.amr 2>&1' % M).strip().replace('\n', ' '))
    time.sleep(1)
    before = logsize()
    print('start:', sh('%s start %s --index 2>&1' % (M, APPID)).strip().replace('\n', ' '))
    time.sleep(4)
    out = sh('tail -c +%d %s' % (before + 1, LOG))
    lines = out.splitlines()
    print('\n--- 新增日志（关键行）---')
    for l in lines:
        if re.search(r'dshpen|视图|探测|首次|prototype|TypeError|bytecode|stat failed|'
                     r'read jsfm|appCreated|screen |缓存|服务器|global|Error\]|not a function', l):
            print('   ', l[:300])
    hv = any('视图[' in l for l in lines)
    he = any(re.search(r'prototype|bytecode function|cannot read|not a function|read jsfm', l) for l in lines)
    gbl = [l for l in lines if '探测' in l]
    print('\n>>> 渲染=%s 致命错误=%s' % (hv, he))
    for l in gbl:
        print('>>> 探测行:', l[:600])
    sh('%s capture /tmp/dsh_F.png 2>&1' % M)
    subprocess.run([adb, 'pull', '/tmp/dsh_F.png', os.path.join(HERE, 'screen_F.png')],
                   capture_output=True, timeout=60)
    print('capture', os.path.getsize(os.path.join(HERE, 'screen_F.png')))

if __name__ == '__main__':
    main()
