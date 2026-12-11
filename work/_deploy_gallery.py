# -*- coding: utf-8 -*-
"""部署 randompic 相册定稿包（df824c5）并抓取 [RP] gallery 日志（UTF-16LE 解码）。

设备物理离线时本脚本会打印 no devices/emulators found；把笔重新插上 USB 后直接重跑即可。
相册定稿版没有自动 PROBE 钩子 —— 装好后需从桌面点进随机图，点「相」按钮进相册，
若看不到图再点「换方式」轮换 file/base64/data。日志里会留下
  [RP] gallery count= / show # / loaded / error / stage= / b64 len= / SAVED
供确认哪种 scheme 真正生效。
"""
import os, subprocess, time

ADB = r'E:\A DL\adb.exe'
AMR = r'E:\A CODING\LoliCVi\projects\randompic\randompic.1.0.0.amr'
APPID = '8001793430497120'
LD = 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs'
CLI = '/usr/bin/miniapp_cli'

def sh(args, timeout=180):
    try:
        r = subprocess.run([ADB] + args, capture_output=True, timeout=timeout)
        out = r.stdout.decode('utf-8', 'replace')
        err = r.stderr.decode('utf-8', 'replace')
        return out + (('\n[stderr] ' + err) if err.strip() else '')
    except Exception as e:
        return 'ERR ' + str(e)

def rem(cmd, timeout=180):
    return sh(['shell', cmd], timeout)

def main():
    print('=== devices ===')
    d = sh(['devices'])
    print(d)
    if 'device' not in d.replace('List of devices attached', ''):
        print('!! 设备离线，跳过部署；重插 USB 后重跑本脚本。')
        return
    # 未认证时先 auth
    probe = rem('echo PING')
    if 'auth' in probe.lower() and 'PING' not in probe:
        print('=== auth ===')
        print(sh(['shell', 'auth'], timeout=30))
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

    print('=== 请现在从桌面点进随机图，点「相」进相册；等 25s 抓日志 ===')
    time.sleep(25)

    lpath = r'E:\A CODING\LoliCVi\work\_gallery_log.tmp'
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
    print('=== last 90 [RP] lines ===')
    for l in rp[-90:]:
        print(l.replace('\r', ''))

    print('=== album dir ===')
    print(rem('ls -l /userdisk/Favorite/Pictures/ 2>&1 | head -n 30'))
    print('=== sys Pictures (rp_*) ===')
    print(rem('ls -l /userdisk/Pictures/rp_* 2>&1 | head -n 20'))

if __name__ == '__main__':
    main()
