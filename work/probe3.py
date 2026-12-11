import subprocess, re
adb = r'E:\A DL\adb.exe'
BASE = '/userdisk/secondary/miniapp/data/mini_app/pkg'
def sh(cmd, timeout=90):
    p = subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=timeout)
    return p.stdout.decode('utf-8', errors='replace')
def clean(s):
    return re.sub(r'\x1b\[[0-9;]*m', '', s)

print('===== A) 各 app 的 libs/ 内容 =====')
for appid in ('8001891010070002','8001793430497120','8001793132491307','8002026091900004'):
    print('---', appid, '---')
    print(clean(sh('ls -1 %s/%s/a/libs/ 2>/dev/null' % (BASE, appid))) or '(无 libs 目录)')

print()
print('===== B) 设备原生库目录 /oem/YoudaoDictPen/output/libs =====')
print(clean(sh('ls -1 /oem/YoudaoDictPen/output/libs/ 2>/dev/null | head -60')))

print()
print('===== C) 框架 .bin 里字符串搜 global/fs 模块注册 =====')
for f in ('jsfm-nvue.js.bin','js-framework.min.bin','jsfm-service.js.bin'):
    out = sh("strings /etc/miniapp/resources/framework/%s 2>/dev/null | grep -iE 'registerCModule|js_modules|\\bfs\\b|\\bglobal\\b|globalModule|jsapi_bridge' | head -30" % f)
    print('---', f, '---')
    print(out[:1500])

print()
print('===== D) 全设备搜 fs.js / global.js 模块文件 =====')
print(clean(sh("find / -name 'fs.js*' -o -name 'global.js*' 2>/dev/null | grep -v proc | head -30")))
