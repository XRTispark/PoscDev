# -*- coding: utf-8 -*-
"""扫描设备上所有 libjsapi*.so 的 GLIBCXX 需求（用 find 列举，逐个 strings）。"""
import re, subprocess

ADB = r'E:\A DL\adb.exe'
PAT = re.compile(rb'GLIBCXX_([0-9]+\.[0-9]+\.[0-9]+)')


def sh(cmd):
    return subprocess.run([ADB, 'shell', cmd], capture_output=True).stdout


def vt(s):
    return tuple(int(x) for x in s.split('.'))


def main():
    out = sh('strings /lib/libstdc++.so.6 2>/dev/null')
    dev = set(m.decode() for m in PAT.findall(out))
    dev_max = max(dev, key=vt)
    print('设备 libstdc++ 最高: GLIBCXX_%s' % dev_max)
    print()

    listing = sh("find /userdisk/secondary/miniapp/data/mini_app/pkg -name 'libjsapi*.so' 2>/dev/null")
    files = [x.strip() for x in listing.decode('utf-8', 'replace').splitlines() if x.strip().endswith('.so')]
    print('找到 %d 个 libjsapi*.so' % len(files))
    print()

    rows = []
    for f in files:
        d = sh('strings %s 2>/dev/null' % f)
        need = set(m.decode() for m in PAT.findall(d))
        if not need:
            continue
        mx = max(need, key=vt)
        appid = f.split('/pkg/')[-1].split('/')[0]
        rows.append((mx, appid, f.split('/')[-1], vt(mx) > vt(dev_max)))

    rows.sort(key=lambda r: vt(r[0]), reverse=True)
    print('%-18s %-6s %-18s %s' % ('需要', '状态', 'appid', '库'))
    print('-' * 100)
    for mx, appid, lib, bad in rows:
        print('%-18s %-6s %-18s %s' % ('GLIBCXX_' + mx, 'FAIL' if bad else 'ok', appid, lib))

    bad = sorted(set(r[1] for r in rows if r[3]))
    print()
    print('=== GLIBCXX 不兼容的应用 (%d 个) ===' % len(bad))
    for a in bad:
        print('  ', a)


if __name__ == '__main__':
    main()
