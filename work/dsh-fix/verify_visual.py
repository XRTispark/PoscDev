# -*- coding: utf-8 -*-
"""放大截图确认 UI 内容 + 读元宝 app.js 装配段做对照。"""
import os, subprocess
adb = r'E:\A DL\adb.exe'
HERE = os.path.dirname(os.path.abspath(__file__))
M = 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli'
BASE = '/userdisk/secondary/miniapp/data/mini_app/pkg'

def sh(cmd, timeout=120):
    p = subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=timeout)
    return p.stdout.decode('utf-8', errors='replace')

# 重新抓两张（此时应已进入 setup 页）
sh('%s capture /tmp/verify_c.png 2>&1' % M)
sh('%s captureFB /tmp/verify_fb.png 2>&1' % M)
for n in ('verify_c.png', 'verify_fb.png'):
    subprocess.run([adb, 'pull', '/tmp/' + n, os.path.join(HERE, n)], capture_output=True, timeout=60)
    print('pulled', n, os.path.getsize(os.path.join(HERE, n)))

# 放大
try:
    from PIL import Image
    for n, scale in (('verify_c.png', 3), ('verify_fb.png', 2)):
        p = os.path.join(HERE, n)
        im = Image.open(p).convert('RGB')
        up = im.resize((im.width * scale, im.height * scale), Image.LANCZOS)
        out = os.path.join(HERE, n.replace('.png', '_big.png'))
        up.save(out)
        print('upscaled', out, up.size)
except ImportError:
    print('Pillow 不可用')

print('\n===== 元宝 app.js 装配段（tail -140）=====')
t = sh('tail -140 %s/8001749644971193/a/app.js' % BASE)
print(t[:9000])
print('\n===== 元宝 app.js 里 useDefaultBasePageClass / isSingleJsBundle / setViewPort =====')
print(sh('grep -n "useDefaultBasePageClass\\|isSingleJsBundle\\|setViewPort\\|__AppClazz\\|onLaunch" %s/8001749644971193/a/app.js' % BASE))
