# -*- coding: utf-8 -*-
"""词典笔上现有 3 个 appName=笔上DSH 的包，只保留最终修复包 8001891010070002，
卸载两个对照实验变体 8001891010070091(C) / 8001891010070094(F)。

判定依据：
  0002 = 原版 appid，桌面图标原本就指向它；用 F 的全部源码改造 + -M global
         重编，三次验收全绿；app.js.bin 45085 B / md5 ae76495ff4c26973340a46a20c8e8c0e
  0091 = 变体 C（删了 global import，中文 IME 失效），app.js.bin 45115 B，实验品
  0094 = 变体 F（独立 appid 验证 -M global 路线），app.js.bin 45087 B，实验品
本地 amr 都还在 work/dsh-fix/，随时可恢复，卸载可逆。
"""
import subprocess, os, json

ADB = r'E:\A DL\adb.exe'
M = 'LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli'
PKG_ROOT = '/userdisk/secondary/miniapp/data/mini_app/pkg'
KEEP = '8001891010070002'
REMOVE = ['8001891010070091', '8001891010070094']
EXPECT_MD5 = 'ae76495ff4c26973340a46a20c8e8c0e'   # 最终包 app.js.bin

def sh(cmd, timeout=120):
    p = subprocess.run([ADB, 'shell', cmd], capture_output=True, timeout=timeout)
    return p.stdout, p.stderr, p.returncode

def main():
    # 0) 连通性
    o, e, rc = sh('echo __OK__')
    print('设备:', o.decode('utf-8', 'replace').strip(), 'rc=%d' % rc)
    if b'__OK__' not in o:
        print('设备未认证/断连，中止'); return

    # 1) 先把要保留的包现状打印出来（含 md5 核对）
    print('\n=== [保留] %s ===' % KEEP)
    o, _, _ = sh('ls -l %s/%s/a/' % (PKG_ROOT, KEEP))
    print(o.decode('utf-8', 'replace').strip())
    o, _, _ = sh('md5sum %s/%s/a/app.js.bin' % (PKG_ROOT, KEEP))
    dev_md5 = o.decode('utf-8', 'replace').split()[0]
    print('设备 md5 :', dev_md5)
    print('预期 md5 :', EXPECT_MD5, '=>', 'MATCH ✓' if dev_md5 == EXPECT_MD5 else '不符，需排查！')
    if dev_md5 != EXPECT_MD5:
        print('保留包字节与最终交付包不一致，为安全起见中止卸载。')
        return

    # 2) 逐个卸载实验变体
    for appid in REMOVE:
        print('\n=== [卸载] %s ===' % appid)
        o, e, rc = sh('%s uninstall %s 2>&1' % (M, appid))
        print('  rc=%d' % rc)
        print('  out:', o.decode('utf-8', 'replace').strip().replace('\n', ' | ')[:400])
        print('  err:', e.decode('utf-8', 'replace').strip().replace('\n', ' | ')[:200])

    # 3) 复核：pkg 目录里还剩几个 笔上DSH
    print('\n=== 复核：仍含 DSH 的 manifest ===')
    o, _, _ = sh('grep -rl "DSH" %s/*/a/manifest.json 2>/dev/null' % PKG_ROOT)
    remaining = [x.strip() for x in o.decode('utf-8', 'replace').splitlines() if x.strip()]
    print('  剩余包:', remaining)
    for f in remaining:
        print('     ', f)
    print('  数量:', len(remaining), '(期望 1)')

    # 4) 复核桌面元数据 packages.json 里这三个 appid 的条目
    print('\n=== 复核 /userdata/.../packages.json 中相关 appid 出现次数 ===')
    o, _, _ = sh('cat /userdata/miniapp/data/mini_app/pkg/packages.json 2>/dev/null')
    txt = o.decode('utf-8', 'replace')
    for a in [KEEP] + REMOVE:
        print('  %s : %d 次' % (a, txt.count(a)))

if __name__ == '__main__':
    main()
