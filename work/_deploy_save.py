# -*- coding: utf-8 -*-
"""部署 randompic 包并抓取保存链路验证日志（UTF-16LE 解码）。"""
import os, sys, subprocess, time, codecs

ADB = r'E:\A DL\adb.exe'
AMR = r'E:\A CODING\LoliCVi\projects\randompic\randompic.1.0.0.amr'
APPID = '8001793430497120'
LD = 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs'
CLI = '/usr/bin/miniapp_cli'

def sh(args, timeout=60):
    try:
        r = subprocess.run([ADB] + args, capture_output=True, timeout=timeout)
        out = r.stdout.decode('utf-8', 'replace')
        err = r.stderr.decode('utf-8', 'replace')
        return out + (('\n[stderr] ' + err) if err.strip() else '')
    except Exception as e:
        return 'ERR ' + str(e)

def rem(cmd, timeout=60):
    return sh(['shell', cmd], timeout)

def main():
    print('=== push ===')
    print(sh(['push', AMR, '/tmp/deploy.amr']))
    print('=== killall ===')
    print(rem('killall miniapp 2>/dev/null; echo KILLED=$?'))
    time.sleep(2)
    print('=== uninstall ===')
    print(rem('%s %s uninstall %s' % (LD, CLI, APPID)))
    print('=== install ===')
    print(rem('%s %s install /tmp/deploy.amr' % (LD, CLI)))
    time.sleep(2)
    print('=== start ===')
    print(rem('%s %s start %s' % (LD, CLI, APPID)))

    # 拉日志基准（字节偏移）
    base = rem('wc -c < /userdata/applog/YD_PEN_APP.log 2>/dev/null || echo 0').strip()
    print('=== log base bytes: ' + base + ' ===')

    # 等自动保存钩子跑完（最多 ~40s）
    print('=== waiting 40s for SAVEPROBE ===')
    time.sleep(40)

    # 抓日志
    lpath = r'E:\A CODING\LoliCVi\work\_save_log.tmp'
    print(sh(['pull', '/userdata/applog/YD_PEN_APP.log', lpath]))
    try:
        raw = open(lpath, 'rb').read()
        if raw[:2] in (b'\xff\xfe', b'\xfe\xff'):
            txt = raw.decode('utf-16-le', 'replace')
        else:
            txt = raw.decode('utf-8', 'replace')
    except Exception as e:
        print('decode err ' + str(e)); return
    lines = txt.splitlines()
    rp = [l for l in lines if '[RP]' in l]
    print('=== total lines %d, [RP] lines %d ===' % (len(lines), len(rp)))
    print('=== last 70 [RP] lines ===')
    for l in rp[-70:]:
        print(l.replace('\r', ''))

    # 检查落盘文件
    print('=== find rp_ files ===')
    print(rem('ls -l /userdisk/Pictures/rp_*.jpg 2>&1; echo ---; ls -l /userdisk/Favorite/rp_*.jpg 2>&1'))

if __name__ == '__main__':
    main()
