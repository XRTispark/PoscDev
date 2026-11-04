#!/usr/bin/env python3

# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

"""Build .amr package with compiled bytecode."""

import zipfile
import json
import hashlib
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ICON_PNG = os.path.join(SCRIPT_DIR, "icon.png")
APP_JS_BIN = os.path.join(SCRIPT_DIR, "app.js.bin")
BASE_AMR = "releases/cvi/loli_cvi_v1.12.106.amr"
OUT_AMR = os.path.join(SCRIPT_DIR, "projects/browser-miniapp.1.0.0.amr")

APPID = "8001793132491307"
VERSION = "1.0.0"
APP_NAME = "\u6d4f\u89c8\u5668"

def md5(data):
    return hashlib.md5(data).hexdigest()

def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()

def main():
    print("=" * 60)
    print("Building .amr with compiled bytecode")
    print("=" * 60)

    # Read compiled bytecode
    if not os.path.exists(APP_JS_BIN):
        print("Error: app.js.bin not found. Run extract_bytecode.py first.")
        return
    bundle_bytes = read_bytes(APP_JS_BIN)
    print(f"app.js.bin: {len(bundle_bytes)} bytes (first 4: {bundle_bytes[:4].hex()})")

    # Read icon
    icon_data = read_bytes(ICON_PNG)
    print(f"ios_icon.png: {len(icon_data)} bytes")

    # Extract libjsapi_bridge.so from existing AMR
    print("Extracting libjsapi_bridge.so from releases/cvi/loli_cvi_v1.12.106.amr...")
    with zipfile.ZipFile(BASE_AMR, "r") as z:
        so_data = z.read("libs/libjsapi_bridge.so")
    print(f"libs/libjsapi_bridge.so: {len(so_data)} bytes")

    # Generate manifest
    manifest = {
        "appName": APP_NAME,
        "version": VERSION,
        "appid": APPID,
        "icon": "ios_icon.png",
        "quickjs": {
            "version": "20200705",
            "bigNum": False
        },
        "cert": {
            "app.js.bin": {
                "size": len(bundle_bytes),
                "md5": md5(bundle_bytes)
            },
            "ios_icon.png": {
                "size": len(icon_data),
                "md5": md5(icon_data)
            },
            "libs/libjsapi_bridge.so": {
                "size": len(so_data),
                "md5": md5(so_data)
            }
        }
    }

    manifest_bytes = json.dumps(manifest, indent=2, ensure_ascii=False).encode("utf-8")
    print(f"manifest.json: {len(manifest_bytes)} bytes")

    # Package
    print("\nPackaging as .amr...")
    with zipfile.ZipFile(OUT_AMR, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("app.js.bin", bundle_bytes)
        z.writestr("ios_icon.png", icon_data)
        z.writestr("libs/libjsapi_bridge.so", so_data)
        z.writestr("manifest.json", manifest_bytes)

    amr_size = os.path.getsize(OUT_AMR)
    print(f"\nBuild complete: {OUT_AMR}")
    print(f"Size: {amr_size} bytes ({amr_size / 1024 / 1024:.2f} MB)")

if __name__ == "__main__":
    main()
