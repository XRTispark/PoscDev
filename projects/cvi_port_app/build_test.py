#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

"""构建最简测试版 .amr"""
import os
import sys
import json
import hashlib
import zipfile

APP_NAME = "测试应用"
APP_ID = "8001799999999998"
VERSION = "1.0.0"
ICON_NAME = "ios_icon.png"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_AMR = os.path.join(BASE_DIR, 'test_app.amr')
CVI_SO_PATH = 'libs/installed_cvi_original.so'

JS_FILE = os.path.join(BASE_DIR, 'test_simple.js')


def make_icon():
    return (b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
            b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xff\xff?'
            b'\x00\x05\xfe\x02\xfe\xa3\x00\x00\x00\x00IEND\xaeB`\x82')


def build():
    print(f'构建测试应用')
    
    with open(JS_FILE, 'r', encoding='utf-8') as f:
        js = f.read()
    
    bundle = js.encode('utf-8')
    print(f'app.js.bin: {len(bundle)} 字节')
    
    icon_data = make_icon()
    
    with open(CVI_SO_PATH, 'rb') as f:
        so_data = f.read()
    
    def md5(d): return hashlib.md5(d).hexdigest()
    
    manifest = {
        "appName": APP_NAME,
        "version": VERSION,
        "appid": APP_ID,
        "icon": ICON_NAME,
        "quickjs": {"version": "20200705", "bigNum": False},
        "cert": {
            "app.js.bin": {"size": len(bundle), "md5": md5(bundle)},
            ICON_NAME: {"size": len(icon_data), "md5": md5(icon_data)},
            "libs/libjsapi_bridge.so": {"size": len(so_data), "md5": md5(so_data)}
        }
    }
    manifest_bytes = json.dumps(manifest, indent=2, ensure_ascii=False).encode('utf-8')
    
    with zipfile.ZipFile(OUT_AMR, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('app.js.bin', bundle)
        z.writestr(ICON_NAME, icon_data)
        z.writestr('libs/libjsapi_bridge.so', so_data)
        z.writestr('manifest.json', manifest_bytes)
    
    print(f'输出: {OUT_AMR} ({os.path.getsize(OUT_AMR)/1024/1024:.2f} MB)')
    print('完成!')


if __name__ == '__main__':
    build()
