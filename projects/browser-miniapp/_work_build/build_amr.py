"""
Build browser-miniapp.amr from compiled JavaScript.
Strategy: Take existing LoliCVi .amr as base, replace index.js.bin
with plain JS (QuickJS can eval source code, not just bytecode).
"""
import zipfile
import json
import hashlib
import io
import os

BASE_AMR = r"e:\A CODING\LoliCVi\loli_cvi_v1.12.106.amr"
COMPILED_JS = r"e:\A CODING\LoliCVi\browser-miniapp\dist\index.compiled.js"
BASE_PAGE_JS = r"e:\A CODING\LoliCVi\browser-miniapp\src\base-page.js"
APP_JS = r"e:\A CODING\LoliCVi\browser-miniapp\src\app.js"
ICON_PNG = r"e:\A CODING\LoliCVi\browser-miniapp\icon.png"
OUT_AMR = r"e:\A CODING\LoliCVi\browser-miniapp\browser-miniapp.1.0.0.amr"

APPID = "8001793132491307"
VERSION = "1.0.0"
APP_NAME = "浏览器"


def md5(data):
    return hashlib.md5(data).hexdigest()


def read_file(path):
    with open(path, "rb") as f:
        return f.read()


# Read compiled page component
compiled_js = read_file(COMPILED_JS).decode("utf-8")

# Read base-page.js
base_page_js = read_file(BASE_PAGE_JS).decode("utf-8")

# Read app.js
app_js = read_file(APP_JS).decode("utf-8")

# Read icon
icon_data = read_file(ICON_PNG)

# Read libjsapi_bridge.so from base .amr
with zipfile.ZipFile(BASE_AMR, "r") as z:
    so_data = z.read("libs/libjsapi_bridge.so")
print(f"libjsapi_bridge.so: {len(so_data)} bytes")

# === Build single bundle app.js ===
# Combine: base-page + index component + app entry into one file
# The falcon-ui runtime loads app.js.bin as the entry point.
# In single-js-bundle mode, all modules are in one file.

bundle = """// ===== falcon-ui browser-miniapp single bundle =====

// ===== BasePage (from template) =====
"""
bundle += base_page_js

bundle += """

// ===== Index page component (compiled from .vue) =====
"""
# Replace 'export default' with variable assignment
index_component_js = compiled_js.replace("export default {", "var __indexComponent = {")
bundle += index_component_js

bundle += """

// ===== Module loader =====
var __bundleModules = {
  'pages/index/index.vue': function() { return __indexComponent; },
  './base-c3e32094.js': function() { return { BasePage: BasePage, default: BasePage }; }
};

globalThis.__loadModuleDefault = function(path) {
  var factory = __bundleModules[path];
  if (factory) return factory();
  return null;
};

// ===== App class =====
class App extends $falcon.App {
  constructor() {
    super();
  }
  onLaunch(options) {
    super.onLaunch(options);
    var designWidth = 960;
    var screenWidth = 960;
    var screenHeight = 266;
    try {
      if ($falcon.env && $falcon.env.screenWidth) {
        screenWidth = $falcon.env.screenWidth;
        if ($falcon.env.screenHeight) {
          screenHeight = $falcon.env.screenHeight;
        }
        designWidth = screenWidth;
      }
    } catch (err) {
      console.log('viewport detect failed: ' + err);
    }
    try {
      this.setViewPort(designWidth);
    } catch (err) {
      console.log('setViewPort failed: ' + err);
    }
    this.screenInfo = {
      renderWidth: designWidth,
      renderHeight: screenHeight,
      screenWidth: screenWidth,
      screenHeight: screenHeight,
      designWidth: designWidth
    };
    $falcon.useDefaultBasePageClass(BasePage);
    this.__pages = {
      'pages/index/index.vue': 'index'
    };
  }
  onShow() {
    super.onShow();
  }
  onHide() {
    super.onHide();
  }
  onDestroy() {
    super.onDestroy();
  }
}

try {
  globalThis['window'] = {
    requestAnimationFrame: requestAnimationFrame,
    cancelAnimationFrame: cancelAnimationFrame
  };
} catch (err) {
  console.log(err);
}

try {
  globalThis['process'] = {
    env: {
      NODE_ENV: 'production'
    }
  };
} catch (err) {
  console.log(err);
}

export default App;
"""

bundle_bytes = bundle.encode("utf-8")
print(f"Bundle (app.js.bin): {len(bundle_bytes)} bytes")

# === Build manifest.json ===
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

# === Package as .amr (ZIP) ===
with zipfile.ZipFile(OUT_AMR, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("app.js.bin", bundle_bytes)
    z.writestr("ios_icon.png", icon_data)
    z.writestr("libs/libjsapi_bridge.so", so_data)
    z.writestr("manifest.json", manifest_bytes)

amr_size = os.path.getsize(OUT_AMR)
print(f"\nDone: {OUT_AMR}")
print(f"Size: {amr_size} bytes ({amr_size/1024/1024:.2f} MB)")
print(f"Files: app.js.bin, ios_icon.png, libs/libjsapi_bridge.so, manifest.json")
