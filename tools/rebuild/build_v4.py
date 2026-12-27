#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建証呔 APP CVI 移植 v4 包：
- 替换 libjsapi_bridge.so 为模块名改为 lolib 的 CVI bridge（保留 Shell/Video/Spell 等）
- 新增 libjsapi_bridge_ext.so（bridge 模块：Camera/Chaty/HttpServer + Spell 补方法）
- 替换 libjsapi_account_http.so 为真实 libcurl 实现
- 替换 libjsapi_pstore_license.so 为异步/同步兼容实现
- 同步 manifest.json cert
"""
import hashlib
import json
import os
import shutil
import sys
import zipfile

BASE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.abspath(os.path.join(BASE, '..', '..'))
SRC_AMR = os.environ.get('SRC_AMR', '/tmp/zc/zc-v3.amr')
NATIVE = os.path.join(WS, 'work', 'native')
OUT_AMR = os.environ.get('OUT_AMR', os.path.join(WS, 'work', 'zc', 'zc-v4.amr'))
WORK = '/tmp/zc-v4-build'


def md5_of(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def main():
    if os.path.isdir(WORK):
        shutil.rmtree(WORK)
    os.makedirs(WORK)
    with zipfile.ZipFile(SRC_AMR) as z:
        z.extractall(WORK)

    # 替换/新增原生库
    shutil.copy2(os.path.join(NATIVE, 'libjsapi_bridge_cvi_patched.so'),
                 os.path.join(WORK, 'libs', 'libjsapi_bridge.so'))
    shutil.copy2(os.path.join(NATIVE, 'libjsapi_bridge_ext.so'),
                 os.path.join(WORK, 'libs', 'libjsapi_bridge_ext.so'))
    shutil.copy2(os.path.join(NATIVE, 'libjsapi_account_http.so'),
                 os.path.join(WORK, 'libs', 'libjsapi_account_http.so'))
    shutil.copy2(os.path.join(NATIVE, 'libjsapi_pstore_license.so'),
                 os.path.join(WORK, 'libs', 'libjsapi_pstore_license.so'))

    # 更新 manifest cert
    mpath = os.path.join(WORK, 'manifest.json')
    m = json.load(open(mpath, encoding='utf-8'))
    cert = m.setdefault('cert', {})
    for root, _dirs, files in os.walk(WORK):
        for fn in files:
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, WORK).replace(os.sep, '/')
            if rel == 'manifest.json':
                continue
            data = open(full, 'rb').read()
            cert[rel] = {'size': len(data), 'md5': md5_of(data)}
    # 移除不存在文件的 cert 条目
    for k in list(cert.keys()):
        if not os.path.exists(os.path.join(WORK, k)):
            del cert[k]
    with open(mpath, 'w', encoding='utf-8') as f:
        json.dump(m, f, ensure_ascii=False, separators=(',', ':'))

    # 重新打包
    if os.path.exists(OUT_AMR):
        os.remove(OUT_AMR)
    os.makedirs(os.path.dirname(OUT_AMR), exist_ok=True)
    with zipfile.ZipFile(OUT_AMR, 'w', zipfile.ZIP_DEFLATED) as z:
        for root, _dirs, files in os.walk(WORK):
            for fn in sorted(files):
                full = os.path.join(root, fn)
                rel = os.path.relpath(full, WORK).replace(os.sep, '/')
                z.write(full, rel)
    print('built', OUT_AMR, os.path.getsize(OUT_AMR), 'md5', md5_of(open(OUT_AMR, 'rb').read()))


if __name__ == '__main__':
    main()
