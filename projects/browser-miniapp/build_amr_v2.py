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

"""Clean build script for Browser Miniapp - ES5 single bundle.

Key differences from previous build scripts:
- No regex ES6 cleanup (source files are already ES5)
- No mock runtime objects ($falcon, bridge provided by device)
- No ES6 class syntax (uses prototype inheritance)
- Includes CSS as inline string for falcon-ui style injection
"""

import zipfile
import json
import hashlib
import os
import subprocess
import sys

# Paths (relative to script directory)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_AMR = "releases/cvi/loli_cvi_v1.12.106.amr"
BASE_PAGE_JS = os.path.join(SCRIPT_DIR, "src", "base_page_es5.js")
COMPILED_JS = os.path.join(SCRIPT_DIR, "dist", "index.compiled.js")
APP_JS = os.path.join(SCRIPT_DIR, "src", "app_entry_es5.js")
ICON_PNG = os.path.join(SCRIPT_DIR, "icon.png")
CSS_FILE = os.path.join(SCRIPT_DIR, "dist", "index.compiled.css")
OUT_AMR = os.path.join(SCRIPT_DIR, "projects/browser-miniapp.1.0.0.amr")

# App config
APPID = "8001793132491307"
VERSION = "1.0.0"
APP_NAME = "\u6d4f\u89c8\u5668"


def md5(data):
    return hashlib.md5(data).hexdigest()


def read_text(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def run_vue_compiler():
    """Run compile_vue.js to generate dist/index.compiled.js"""
    print("Running Vue template compiler...")
    result = subprocess.run(
        ["node", "compile_vue.js"],
        cwd=SCRIPT_DIR,
        capture_output=True,
        text=True
    )
    if result.returncode != 0:
        print("ERROR: Vue compilation failed!")
        print(result.stderr)
        sys.exit(1)
    print(result.stdout.strip())


def prepare_css():
    """Read CSS and remove LESS imports, return plain CSS string"""
    try:
        css = read_text(CSS_FILE)
        # Remove LESS @import lines
        lines = [line for line in css.split("\n") if not line.strip().startswith("@import")]
        return "\n".join(lines)
    except FileNotFoundError:
        return ""


def build_bundle():
    """Build the single JS bundle from ES5 source files"""
    base_page_js = read_text(BASE_PAGE_JS)
    compiled_js = read_text(COMPILED_JS)
    app_js = read_text(APP_JS)
    css = prepare_css()

    # Escape CSS for embedding in JS string
    css_escaped = css.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n")

    bundle = """// ===== Browser Miniapp - ES5 Single Bundle =====
// $falcon and bridge are provided by device runtime - NOT mocked
// All code is ES5 compatible (prototype inheritance, no class/extends)

// ===== BasePage (ES5, prototype inheritance) =====
""" + base_page_js + """

// ===== Page Component (compiled from Vue, ES5) =====
""" + compiled_js + """

// ===== Inline CSS (for falcon-ui style injection) =====
var __pageCSS = '""" + css_escaped + """';

// ===== App Entry (ES5, prototype inheritance) =====
""" + app_js + """

// ===== Module Loader (for source code mode) =====
var __bundleModules = {
  'pages/index/index.vue': function() {
    var mod = { default: __indexComponent };
    return mod;
  },
  './base-page.js': function() {
    return { BasePage: BasePage, default: BasePage };
  },
  './base-c3e32094.js': function() {
    return { BasePage: BasePage, default: BasePage };
  },
  'base-6b8d48b2.js': function() {
    return { BasePage: BasePage, default: BasePage };
  }
};

function __loadModule(path) {
  var factory = __bundleModules[path];
  if (factory) return factory();
  return null;
}

// ===== CSS Injection (try multiple methods) =====
try {
  if (typeof $falcon !== 'undefined' && $falcon.addStyle) {
    $falcon.addStyle(__pageCSS);
  }
} catch (e) {}

try {
  if (typeof $falcon !== 'undefined' && $falcon.injectStyle) {
    $falcon.injectStyle(__pageCSS);
  }
} catch (e) {}

// ===== Export App for runtime =====
// Runtime may use CommonJS-style module.exports or look for global App
try {
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = App;
    module.exports.default = App;
  }
} catch (e) {}

// App is already a global function (constructor)
// __indexComponent is already a global variable
// BasePage is already a global function (constructor)
"""

    return bundle.encode("utf-8")


def main():
    print("=" * 60)
    print("Browser Miniapp - Clean ES5 Build")
    print("=" * 60)

    # Step 1: Compile Vue template
    run_vue_compiler()

    # Step 2: Read source files and build bundle
    print("\nBuilding ES5 bundle...")
    bundle_bytes = build_bundle()
    print(f"  app.js.bin: {len(bundle_bytes)} bytes")

    # Step 3: Read icon
    icon_data = read_bytes(ICON_PNG)
    print(f"  ios_icon.png: {len(icon_data)} bytes")

    # Step 4: Extract libjsapi_bridge.so from existing AMR
    print("Extracting libjsapi_bridge.so from releases/cvi/loli_cvi_v1.12.106.amr...")
    with zipfile.ZipFile(BASE_AMR, "r") as z:
        so_data = z.read("libs/libjsapi_bridge.so")
    print(f"  libs/libjsapi_bridge.so: {len(so_data)} bytes")

    # Step 5: Generate manifest.json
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
    print(f"  manifest.json: {len(manifest_bytes)} bytes")

    # Step 6: Package as ZIP (.amr)
    print("\nPackaging as .amr...")
    with zipfile.ZipFile(OUT_AMR, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("app.js.bin", bundle_bytes)
        z.writestr("ios_icon.png", icon_data)
        z.writestr("libs/libjsapi_bridge.so", so_data)
        z.writestr("manifest.json", manifest_bytes)

    amr_size = os.path.getsize(OUT_AMR)
    print(f"\n{'=' * 60}")
    print(f"Build complete: {OUT_AMR}")
    print(f"Size: {amr_size} bytes ({amr_size / 1024 / 1024:.2f} MB)")
    print(f"{'=' * 60}")
    print(f"\nFiles in package:")
    print(f"  app.js.bin              ({len(bundle_bytes)} bytes)")
    print(f"  ios_icon.png             ({len(icon_data)} bytes)")
    print(f"  libs/libjsapi_bridge.so  ({len(so_data)} bytes)")
    print(f"  manifest.json            ({len(manifest_bytes)} bytes)")


if __name__ == "__main__":
    main()
