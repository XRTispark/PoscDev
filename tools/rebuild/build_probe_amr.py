# -*- coding: utf-8 -*-
"""把 JS 源码打包成最小 amr（用 loli 的框架约定）。

依赖：qjsc 编译字节码不可用（设备字节码版本 1 vs 本地版本 2），
      所以这里直接把 JS 源码当 app.js.bin 放进去试试（框架可能支持源码）。
"""
import os, sys, json, zipfile, hashlib

SO = r'E:\A CODING\LoliCVi\work\loli_ref\libjsapi_bridge.so'
SO_KEY = 'libs/libjsapi_bridge.so'


def md5(data):
    return hashlib.md5(data).hexdigest()


def build(js_path, out_amr, appid, name, version='1.0.0', with_so=False):
    js = open(js_path, 'rb').read()
    files = {'app.js.bin': js}
    if with_so:
        files[SO_KEY] = open(SO, 'rb').read()

    cert = {k: {'size': len(v), 'md5': md5(v)} for k, v in files.items()}
    manifest = {
        'appName': name,
        'version': version,
        'appid': appid,
        'icon': '',
        'quickjs': {'version': '20200705', 'bigNum': False},
        'cert': cert,
    }

    with zipfile.ZipFile(out_amr, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('manifest.json', json.dumps(manifest, indent=2, ensure_ascii=False))
        for k, v in files.items():
            z.writestr(k, v)

    print('built %s  %d B  entries=%d' % (out_amr, os.path.getsize(out_amr), len(files) + 1))
    for k, v in files.items():
        print('   %-28s %d' % (k, len(v)))


if __name__ == '__main__':
    js_path, out_amr, appid, name = sys.argv[1:5]
    with_so = '--so' in sys.argv
    build(js_path, out_amr, appid, name, with_so=with_so)
