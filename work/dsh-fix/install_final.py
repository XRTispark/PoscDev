# -*- coding: utf-8 -*-
"""最终验收：卸载原版 0002 → 安装交付包 dsh_pen_fixed.amr → 启动 → 读日志。
用的是交付给用户的同一个字节。"""
import subprocess, time, re, os
adb = r'E:\A DL\adb.exe'
HERE = os.path.dirname(os.path.abspath(__file__))
M = 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli'
LOG = '/userdata/applog/DictPen_20261114_200105.log'
APPID = '8001891010070002'
AMR = os.path.join(HERE, 'dsh_pen_fixed.amr')

def sh(cmd, timeout=120):
    p = subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=timeout)
    return p.stdout.decode('utf-8', 'replace')
def logsize():
    return int(re.sub(r'\D', '', sh('wc -c < ' + LOG).strip()) or 0)

def main():
    print('[1] uninstall 原版:', sh('%s uninstall %s 2>&1' % (M, APPID)).strip().replace('\n',' '))
    time.sleep(0.5)
    p = subprocess.run([adb, 'push', AMR, '/tmp/dsh_pen_fixed.amr'], capture_output=True, timeout=120)
    print('[2] push:', p.stdout.decode('utf-8','replace').strip(), p.stderr.decode('utf-8','replace').strip())
    print('[3] install:', sh('%s install /tmp/dsh_pen_fixed.amr 2>&1' % M).strip().replace('\n',' '))
    time.sleep(1)
    before = logsize()
    print('[4] start:', sh('%s start %s --index 2>&1' % (M, APPID)).strip().replace('\n',' '))
    time.sleep(4)
    out = sh('tail -c +%d %s' % (before + 1, LOG))
    lines = out.splitlines()
    print('\n--- 最终包启动日志（关键行）---')
    for l in lines:
        if re.search(r'dshpen|视图|探测|首次|prototype|TypeError|bytecode|stat failed|'
                     r'read jsfm|appCreated|screen |缓存|服务器|global=|Error\]|not a function', l):
            print('   ', l[:320])
    hv = any('视图[' in l for l in lines)
    he = any(re.search(r'prototype|bytecode function|cannot read|read jsfm file failed', l) for l in lines)
    pg = any('global=[' in l and 'textEditFinished' in l for l in lines)  # IME 通了
    print('\n======== 最终判定 ========')
    print('  渲染成功(Vue mounted) =', hv)
    print('  黑屏致命错误消失     =', not he)
    print('  系统中文IME可用      =', pg)
    print('  => 修复', '成功' if (hv and not he and pg) else '需复查')
    return hv, he, pg

if __name__ == '__main__':
    main()
