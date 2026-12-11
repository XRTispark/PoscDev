# -*- coding: utf-8 -*-
"""只测变体 C：字节码 + single-js-bundle，装上→启动→等→截屏→看日志。"""
import os, subprocess, time, re
adb = r'E:\A DL\adb.exe'
HERE = os.path.dirname(os.path.abspath(__file__))
M = 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli'
LOG = '/userdata/applog/DictPen_20261114_200105.log'
APPID = '8001891010070091'
AMR = os.path.join(HERE, 'dsh_C_bin_single.amr')

def sh(cmd, timeout=120):
    p = subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=timeout)
    return p.stdout.decode('utf-8', errors='replace')

def logsize():
    return int(re.sub(r'\D', '', sh('wc -c < ' + LOG).strip()) or 0)

def main():
    before = logsize()
    subprocess.run([adb, 'push', AMR, '/tmp/dsh_C_bin_single.amr'], capture_output=True, timeout=120)
    print('install:', sh('%s install /tmp/dsh_C_bin_single.amr 2>&1' % M).strip())
    time.sleep(1)
    print('start:', sh('%s start %s --index 2>&1' % (M, APPID)).strip())
    time.sleep(4)
    sh('%s capture /tmp/dsh_C2.png 2>&1' % M)
    subprocess.run([adb, 'pull', '/tmp/dsh_C2.png', os.path.join(HERE, 'screen_C2.png')],
                   capture_output=True, timeout=60)
    # 新增日志
    t = sh('tail -c 20000 ' + LOG)
    lines = t.splitlines()
    print('\n--- 本次新增日志（ERROR + dshpen + 关键）---')
    for l in lines:
        if re.search(r'ERROR|dshpen|DSHPEN|视图|探测|appCreated|prototype|TypeError|bytecode|stat failed|libs/|console\(\)', l):
            print('  ', l[:300])
    print('\ncapture:', os.path.join(HERE, 'screen_C2.png'),
          os.path.getsize(os.path.join(HERE, 'screen_C2.png')))

if __name__ == '__main__':
    main()
