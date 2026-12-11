# -*- coding: utf-8 -*-
"""复核：卸载后全盘是否还残留两个实验变体的引用；保留包 0002 在 packages.json
的 3 次出现是否属于单一条目（正常）而非重复注册。"""
import subprocess
ADB = r'E:\A DL\adb.exe'
PKG = '/userdisk/secondary/miniapp/data/mini_app/pkg/packages.json'
PKG2 = '/userdata/miniapp/data/mini_app/pkg/packages.json'
KEEP = '8001891010070002'
GONE = ['8001891010070091', '8001891010070094']

def sh(cmd, timeout=120):
    p = subprocess.run([ADB, 'shell', cmd], capture_output=True, timeout=timeout)
    return p.stdout.decode('utf-8', 'replace')

def main():
    # 1) 两个 packages.json 里 KEEP 的上下文
    for path in (PKG, PKG2):
        txt = sh('cat %s 2>/dev/null' % path)
        print('\n=== %s (len=%d) ===' % (path, len(txt)))
        print('  %s 出现 %d 次' % (KEEP, txt.count(KEEP)))
        for g in GONE:
            print('  %s 出现 %d 次' % (g, txt.count(g)))
        # 打印 KEEP 附近上下文
        idx = 0
        n = 0
        while True:
            i = txt.find(KEEP, idx)
            if i < 0: break
            n += 1
            print('  --- 第%d处上下文 ---' % n)
            print('   ', txt[max(0,i-180):i+180].replace('\n',' '))
            idx = i + 1

    # 2) 全盘找 0091 / 0094 残留（限定配置类目录，跳过日志与已删目录）
    print('\n=== 全盘残留引用（配置/桌面目录）===')
    for g in GONE:
        o = sh('grep -rl "%s" /userdisk/secondary/miniapp/data/ /userdata/miniapp/data/ '
               '/userdata/ 2>/dev/null | grep -v applog | head -n 20' % g)
        lines = [x.strip() for x in o.splitlines() if x.strip()]
        print('  %s -> %d 个文件:' % (g, len(lines)))
        for l in lines: print('     ', l)

    # 3) 列出桌面/启动器可能用的 app 列表文件里 dsh 相关条目
    print('\n=== appName 笔上DSH 在 packages.json 中的条目数 ===')
    txt = sh('cat %s 2>/dev/null' % PKG2)
    # 粗略按 "appName": "笔上DSH" 计数
    print('  "appName": "笔上DSH" 出现次数:', txt.count('"appName": "笔上DSH"'))
    print('  (若为 1 = 桌面只该有一个图标)')

if __name__ == '__main__':
    main()
