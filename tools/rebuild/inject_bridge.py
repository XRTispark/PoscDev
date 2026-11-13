# -*- coding: utf-8 -*-
"""把 loli 的 libjsapi_bridge.so 注入随机图包，重新打包成 amr。

用法: python inject_bridge.py <源包目录> <输出.amr>
"""
import os, sys, json, zipfile, hashlib

SO_SRC = r'E:\A CODING\LoliCVi\work\loli_ref\libjsapi_bridge.so'
SO_KEY = 'libs/libjsapi_bridge.so'


def md5b(b):
    return hashlib.md5(b).hexdigest()


def main():
    src_dir = sys.argv[1]
    out_amr = sys.argv[2]

    so = open(SO_SRC, 'rb').read()
    print('bridge 库: %d B  md5=%s' % (len(so), md5b(so)))

    # 读原 manifest
    mp = os.path.join(src_dir, 'manifest.json')
    manifest = json.loads(open(mp, 'rb').read().decode('utf-8-sig'))
    print('原 appid=%s version=%s appName=%s' % (
        manifest['appid'], manifest['version'], manifest['appName']))

    # 收集源目录文件（跳过 manifest）
    files = {}
    for fn in sorted(os.listdir(src_dir)):
        p = os.path.join(src_dir, fn)
        if not os.path.isfile(p):
            continue
        if fn == 'manifest.json':
            continue
        files[fn] = open(p, 'rb').read()

    # 加入 so
    files[SO_KEY] = so

    # 重建 cert
    cert = {}
    for fn, data in files.items():
        cert[fn] = {'size': len(data), 'md5': md5b(data)}
    manifest['cert'] = cert

    new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)

    with zipfile.ZipFile(out_amr, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('manifest.json', new_manifest)
        for fn, data in files.items():
            z.writestr(fn, data)

    print('\n输出: %s  (%d B)"' % (out_amr, os.path.getsize(out_amr)))
    print('条目: %d' % (len(files) + 1))
    for fn in files:
        print('   %-28s %d' % (fn, len(files[fn])))

    # 验证
    with zipfile.ZipFile(out_amr) as z:
        bad = z.testzip()
        print('\nCRC:', bad or 'OK')
        m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
        miss = [k for k in m['cert'] if k not in z.namelist()]
        print('cert 缺失:', miss or '无')
        d = z.read(SO_KEY)
        print('.so 校验: size=%d md5=%s %s' % (
            len(d), hashlib.md5(d).hexdigest(),
            'OK' if len(d) == len(so) and hashlib.md5(d).hexdigest() == md5b(so) else 'FAIL'))


if __name__ == '__main__':
    main()
