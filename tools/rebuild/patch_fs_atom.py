# -*- coding: utf-8 -*-
"""诊断性 patch：把 atom 'fs' 改成 'ok'（等长），观察错误变化。

目的：确认「加载 fs 模块失败」是否是唯一阻碍。
      若改后错误从 "could not load module 'fs'" 变成 "fs.xxx is not a function"，
      说明模块加载是唯一门槛，后续只要提供等价对象即可。
"""
import os, sys, json, zipfile, hashlib

SRC_DIR = r'E:\A CODING\LoliCVi\work\pkg_144_clean'
OUT = r'E:\A CODING\LoliCVi\releases\cvi\randompic144_fspatch.amr'
SO = r'E:\A CODING\LoliCVi\work\loli_ref\libjsapi_bridge.so'
SO_KEY = 'libs/libjsapi_bridge.so'


def md5(b):
    return hashlib.md5(b).hexdigest()


def main():
    js = bytearray(open(os.path.join(SRC_DIR, 'app.js.bin'), 'rb').read())

    # 定位 '\x04fs' —— atom 表里的 'fs'（长度前缀 0x04 = 2 单元）
    hits = []
    i = 0
    while True:
        j = js.find(b'\x04fs', i)
        if j < 0:
            break
        hits.append(j)
        i = j + 1

    print('命中的 \\x04fs 位置:', ['0x%x' % h for h in hits])
    if not hits:
        print('未找到，退出')
        return

    # 只改 atom 表里那一处（偏移 0xa）
    target = hits[0]
    js[target:target + 3] = b'\x04ok'
    print('已将 0x%x 处的 "fs" 改为 "ok"' % target)

    files = {
        'app.js.bin': bytes(js),
        'app_icon.png': open(os.path.join(SRC_DIR, 'app_icon.png'), 'rb').read(),
        SO_KEY: open(SO, 'rb').read(),
    }

    mp = os.path.join(SRC_DIR, 'manifest.json')
    manifest = json.loads(open(mp, 'rb').read().decode('utf-8-sig'))
    manifest['cert'] = {k: {'size': len(v), 'md5': md5(v)} for k, v in files.items()}

    with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('manifest.json', json.dumps(manifest, indent=2, ensure_ascii=False))
        for k, v in files.items():
            z.writestr(k, v)

    print('输出: %s (%d B)' % (OUT, os.path.getsize(OUT)))
    print('注：仍带 loli 的 bridge 库，确保 bridge 全局存在')


if __name__ == '__main__':
    main()
