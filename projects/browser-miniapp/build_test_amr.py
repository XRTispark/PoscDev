#!/usr/bin/env python3
"""Build .amr WITHOUT libjsapi_bridge.so, matching reference app structure.

Key changes:
1. No libs/ directory (reference apps don't have it)
2. Use module-format bytecode (0x02 0xae) - test if device supports it
3. Minimal manifest (only app.js.bin and icon)
"""
import zipfile, json, hashlib, os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# Use the compiled bytecode (02 ae format)
APP_JS_BIN = os.path.join(SCRIPT_DIR, "app_compiled.bin")
ICON_PNG = os.path.join(SCRIPT_DIR, "icon.png")
OUT_AMR = os.path.join(SCRIPT_DIR, "browser_test.1.0.0.amr")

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
    print("Building test .amr (no .so, module bytecode)")
    print("=" * 60)

    bundle_bytes = read_bytes(APP_JS_BIN)
    print(f"app.js.bin: {len(bundle_bytes)} bytes (tag=0x{bundle_bytes[0]:02x}, ver=0x{bundle_bytes[1]:02x})")

    icon_data = read_bytes(ICON_PNG)
    print(f"ios_icon.png: {len(icon_data)} bytes")

    # Manifest matching reference app structure (no libs entry)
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
            }
        }
    }

    manifest_bytes = json.dumps(manifest, indent=2, ensure_ascii=False).encode("utf-8")
    print(f"manifest.json: {len(manifest_bytes)} bytes")

    # Package
    print("\nPackaging...")
    with zipfile.ZipFile(OUT_AMR, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("app.js.bin", bundle_bytes)
        z.writestr("ios_icon.png", icon_data)
        z.writestr("manifest.json", manifest_bytes)

    amr_size = os.path.getsize(OUT_AMR)
    print(f"\nBuild complete: {OUT_AMR}")
    print(f"Size: {amr_size} bytes ({amr_size / 1024:.1f} KB)")

if __name__ == "__main__":
    main()
