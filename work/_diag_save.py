# -*- coding: utf-8 -*-
import subprocess, sys
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ADB = r'E:\A DL\adb.exe'

def sh(c, t=120):
    r = subprocess.run([ADB, 'shell', c], capture_output=True, timeout=t)
    return (r.stdout + r.stderr).decode('utf-8', 'replace').strip()

def dec(b):
    return b[2:].decode('utf-16-le', 'replace') if b[:2] == b'\xff\xfe' else b.decode('utf-8', 'replace')

APP = '8001793430497120'
base = '/userdisk/secondary/miniapp/data/mini_app/pkg/' + APP

print('=== installed dirs ===')
print(sh('ls -la ' + base + '/ 2>&1 | head -20'))
print('=== manifest ===')
m = sh('cat ' + base + '/a/manifest.json 2>/dev/null || cat ' + base + '/b/manifest.json 2>/dev/null')
print(m[:1500])
print('=== js.bin sizes on device ===')
print(sh('ls -l ' + base + '/*/*.js.bin 2>&1'))

print('=== full [RP] lines from .0 ===')
b0 = subprocess.run([ADB, 'shell', 'cat', '/userdata/applog/YD_PEN_APP.log.0'], capture_output=True, timeout=120).stdout
for l in dec(b0).splitlines():
    if '[RP]' in l:
        print('  ' + l.strip()[:240])

print('=== full [RP] from main log ===')
bm = subprocess.run([ADB, 'shell', 'cat', '/userdata/applog/YD_PEN_APP.log'], capture_output=True, timeout=120).stdout
for l in dec(bm).splitlines():
    if '[RP]' in l:
        print('  ' + l.strip()[:240])

print('=== LRU 09:12 file magic/size ===')
for f in ['00a53db23133a23780611833f3c92e26', '22413766d07fac32431e7d400e9c2853', '8a915969dd24dc8082d449cd87f099f1', '4edac13547c08b575d100aaa0cc8b5dd']:
    print('  ' + f + ': ' + sh('od -An -tx1 -N4 /userdata/miniapp/data/mini_app/cache/lru/' + f + ' 2>/dev/null'))

print('=== rp_* anywhere ===')
print(sh('find /userdisk -name "rp_*" 2>/dev/null | head -20'))
