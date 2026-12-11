import subprocess, re
adb = r'E:\A DL\adb.exe'
BASE = '/userdisk/secondary/miniapp/data/mini_app/pkg'
def sh(cmd, timeout=90):
    p = subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=timeout)
    return p.stdout.decode('utf-8', errors='replace')
def clean(s):
    return re.sub(r'\x1b\[[0-9;]*m', '', s)

print('===== A) 4 个"应能跑"的 app 的 a/ 真实文件 + 头部 =====')
for appid in ('8001793430497120','8001793132491307','8002026091900004','8001749644971193','8001687764241341'):
    listing = clean(sh('ls -1 %s/%s/a/ 2>/dev/null' % (BASE, appid)))
    names = [x.strip() for x in listing.splitlines() if x.strip()]
    heads = []
    for n in names[:8]:
        if n.endswith('.js') or n.endswith('.js.bin'):
            h = sh('head -c 4 %s/%s/a/%s 2>/dev/null | od -An -tx1' % (BASE, appid, n)).strip()
            heads.append('%s=[%s]' % (n, h))
    print(appid, 'n=%d' % len(names), names[:8])
    print('   heads:', ' '.join(heads))

print()
print('===== B) 这些 app 的 manifest 全文（看 cert 键名 / 有无 single-js-bundle） =====')
for appid in ('8001793430497120','8001749644971193'):
    m = sh('cat %s/%s/a/manifest.json 2>/dev/null' % (BASE, appid))
    print('---', appid, '---')
    print(m[:1200])

print()
print('===== C) 框架 jsfm 目录 =====')
print(clean(sh('ls -1 /etc/miniapp/resources/framework/ 2>/dev/null')))
print('--- js_modules ---')
print(clean(sh('ls -1 /etc/miniapp/resources/framework/js_modules/ 2>/dev/null')))
print('--- 找 fs/global 模块(全框架) ---')
print(clean(sh("find /etc/miniapp -iname '*fs*' -o -iname '*global*' 2>/dev/null | head -30")))

print()
print('===== D) jsfm-nvue.js 里 single-js-bundle / app.js.bin / launchApp 相关 =====')
print(clean(sh("grep -n -iE 'single.js.bundle|app.js.bin|js.bin|launchApp|loadPage' /etc/miniapp/resources/framework/jsfm-nvue.js 2>/dev/null | head -40")))
