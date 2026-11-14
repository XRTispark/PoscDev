# -*- coding: utf-8 -*-
"""决定性对照：用正确的 start（不带 --index）分别启动 原版 / 修复版，看日志。
目的：确认 '--index' 是不是我自己引入的伪 bug，以及原版到底能不能渲染。"""
import subprocess, time, re, os
adb = r'E:\A DL\adb.exe'
HERE = os.path.dirname(os.path.abspath(__file__))
M = 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli'
LOG = '/userdata/applog/DictPen_20261114_200105.log'

def sh(cmd, timeout=120):
    p = subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=timeout)
    return p.stdout.decode('utf-8', errors='replace')
def logsize():
    return int(re.sub(r'\D', '', sh('wc -c < ' + LOG).strip()) or 0)

def run(tag, appid, start_args):
    before = logsize()
    print('\n======== %s: start %s %s ========' % (tag, appid, start_args))
    # 先确保不在前台：stop 无命令，直接 start 会重建
    print('  ->', sh('%s start %s %s 2>&1' % (M, appid, start_args)).strip().replace('\n', ' '))
    time.sleep(4)
    # 读取新增字节
    out = sh('tail -c +%d %s' % (before + 1, LOG))
    lines = out.splitlines()
    keys = [l for l in lines if re.search(
        r'dshpen|视图|探测|首次使用|prototype|TypeError|bytecode|stat failed|read jsfm|'
        r'appCreated|launchApp|loadPage|screen |缓存|服务器地址|Error\]', l)]
    for l in keys[-30:]:
        print('   ', l[:280])
    has_view = any('视图[' in l for l in lines)
    has_err = any(re.search(r'prototype|bytecode function|not a function|cannot read', l) for l in lines)
    print('   >>> 渲染=%s  致命错误=%s' % (has_view, has_err))
    return has_view, has_err

# 原版（设备上仍在 8001891010070002）
run('原版 / 裸 start', '8001891010070002', '')
run('原版 / --index', '8001891010070002', '--index')
# 修复版 C（8001891010070091，已安装）
run('修复C / 裸 start', '8001891010070091', '')
run('修复C / --index', '8001891010070091', '--index')
