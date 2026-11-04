#!/usr/bin/env python3
"""Build JS source bundle for qjsc compilation."""
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

def read_text(path):
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def prepare_css():
    try:
        css = read_text(os.path.join(SCRIPT_DIR, "dist", "index.compiled.css"))
        lines = [line for line in css.split("\n") if not line.strip().startswith("@import")]
        return "\n".join(lines)
    except FileNotFoundError:
        return ""

def main():
    base_page_js = read_text(os.path.join(SCRIPT_DIR, "src", "base_page_es5.js"))
    compiled_js = read_text(os.path.join(SCRIPT_DIR, "dist", "index.compiled.js"))
    app_js = read_text(os.path.join(SCRIPT_DIR, "src", "app_entry_es5.js"))
    css = prepare_css()

    # Escape CSS for embedding in JS string
    css_escaped = css.replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n")

    bundle = """// ===== Browser Miniapp - ES5 Single Bundle =====
// $falcon and bridge are provided by device runtime
// All code is ES5 compatible

// ===== BasePage (ES5, prototype inheritance) =====
""" + base_page_js + """

// ===== Page Component (compiled from Vue, ES5) =====
""" + compiled_js + """

// ===== Inline CSS =====
var __pageCSS = '""" + css_escaped + """';

// ===== App Entry (ES5) =====
""" + app_js + """

// ===== Module Loader =====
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

// ===== CSS Injection =====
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

// ===== Export App =====
try {
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = App;
    module.exports.default = App;
  }
} catch (e) {}
"""

    out_path = os.path.join(SCRIPT_DIR, "app_source.js")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(bundle)

    print(f"Source bundle written: {out_path}")
    print(f"Size: {len(bundle.encode('utf-8'))} bytes")

if __name__ == "__main__":
    main()
