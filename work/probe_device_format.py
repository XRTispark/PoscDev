import subprocess, json
adb = r'E:\A DL\adb.exe'
BASE = '/userdisk/secondary/miniapp/data/mini_app/pkg'

def sh(cmd, timeout=90):
    p = subprocess.run([adb, 'shell', cmd], capture_output=True, timeout=timeout)
    return p.stdout.decode('utf-8', errors='replace')

print('===== 1) framework js_modules 有哪些内置模块 =====')
print(sh("ls -1 /etc/miniapp/resources/framework/js_modules/ 2>/dev/null | head -60"))

print('===== 2) 所有 manifest 里 single-js-bundle / 文件名 对比 =====')
out = sh("grep -l 'single-js-bundle' %s/*/a/manifest.json 2>/dev/null" % BASE)
files = [f for f in out.splitlines() if f.strip()]
print('single-js-bundle 数量:', len(files))
for mf in files[:20]:
    appid = mf.split('/')[-3]
    m = sh('cat ' + mf)
    # 列出 a/ 目录文件
    listing = sh('ls -1 %s/%s/a/' % (BASE, appid))
    names = [x.strip() for x in listing.splitlines() if x.strip()]
    # 判断 app.js / app.js.bin 头部字节
    head = ''
    for cand in ('app.js', 'app.js.bin'):
        h = sh('head -c 4 %s/%s/a/%s 2>/dev/null | od -An -tx1' % (BASE, appid, cand)).strip()
        if h:
            head += ' %s=[%s]' % (cand, h)
    sjb = 'true' if 'single-js-bundle": true' in m or 'single-js-bundle":true' in m else '?'
    print('%s sjb=%s files=%s heads=%s' % (appid, sjb, names, head))

print('===== 3) 几个"已知能跑"的 app 的文件头 =====')
for appid in ('8001793430497120', '8001793132491307', '8002026091900004', '8001749644971193'):
    listing = sh('ls -1 %s/%s/a/ 2>/dev/null' % (BASE, appid))
    names = [x.strip() for x in listing.splitlines() if x.strip()]
    heads = []
    for n in names:
        if n.endswith('.js') or n.endswith('.js.bin'):
            h = sh('head -c 6 %s/%s/a/%s 2>/dev/null | od -An -tx1' % (BASE, appid, n)).strip()
            heads.append('%s=[%s]' % (n, h))
    m = sh('cat %s/%s/a/manifest.json 2>/dev/null' % (BASE, appid))
    sjb = ('sjb=true' if 'single-js-bundle": true' in m else ('sjb=false' if 'single-js-bundle": false' in m else 'sjb=none'))
    print(appid, sjb, ' | '.join(heads[:6]))
