# -*- coding: utf-8 -*-
"""把 3 个对照包装到设备，逐个 start + capture + 分析日志。"""
import os, subprocess, time, re
adb = r'E:\A DL\adb.exe'
HERE = os.path.dirname(os.path.abspath(__file__))
M = 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli'
LOG = '/userdata/applog/DictPen_20261114_200105.log'

VARIANTS = [
    ('C', '8001891010070091', 'dsh_C_bin_single.amr'),
    ('D', '8001891010070092', 'dsh_D_src_multi.amr'),
    ('E', '8001891010070093', 'dsh_E_bin_multi.amr'),
]


def sh(cmd, timeout=120):
    p = subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=timeout)
    return p.stdout.decode('utf-8', errors='replace')


def push(amr):
    local = os.path.join(HERE, amr)
    remote = '/tmp/' + amr
    subprocess.run([adb, 'push', local, remote], capture_output=True, timeout=120)
    return remote


def log_size():
    out = sh('wc -c < ' + LOG).strip()
    return int(re.sub(r'\D', '', out) or 0)


def main():
    # 记录起始日志偏移
    start = log_size()
    print('log start offset', start)

    for tag, appid, amr in VARIANTS:
        print('\n================ 变体 %s (%s) ================' % (tag, appid))
        remote = push(amr)
        print('install:', sh('%s install %s 2>&1' % (M, remote)).strip())
        time.sleep(1)
        before = log_size()
        print('start:', sh('%s start %s --index 2>&1' % (M, appid)).strip())
        time.sleep(3)
        cap = '/tmp/dsh_%s.png' % tag
        sh('%s capture %s 2>&1' % (M, cap))
        local_cap = os.path.join(HERE, 'screen_%s.png' % tag)
        subprocess.run([adb, 'pull', cap, local_cap], capture_output=True, timeout=60)
        # 新增日志
        out = sh('tail -c 8000 ' + LOG)
        t = out.decode('utf-8', errors='replace') if isinstance(out, bytes) else out
        # 只看本次相关行
        lines = t.splitlines()
        errs = [l for l in lines if re.search(r'appCreated.*%s|stat failed|TypeError|bytecode|read jsfm|app.js.bin|dshpen|视图|探测' % appid, l)]
        print('--- 新增日志(过滤) ---')
        for l in errs[-25:]:
            print('   ', l[:260])
        print('   capture ->', local_cap, os.path.getsize(local_cap) if os.path.exists(local_cap) else 'MISSING')
        # 卸载，避免累积
        sh('%s uninstall %s 2>&1' % (M, appid))
        print('uninstall done')


if __name__ == '__main__':
    main()
