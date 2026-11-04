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

"""构建 CVI 移植工具 v2 (ES5 兼容版)"""
import os
import sys
import json
import hashlib
import zipfile
import subprocess
import base64

APP_NAME = "CVI移植工具"
APP_ID = "8001799999999999"
VERSION = "1.0.1"
ICON_NAME = "ios_icon.png"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, 'src')
OUT_AMR = os.path.join(BASE_DIR, 'projects/cvi_port_tool_v2.amr')

CVI_SO_PATH = 'libs/installed_cvi_original.so'
VUE_COMPILER = r'projects/browser-miniapp\node_modules\vue-template-compiler\index.js'
NODE_EXE = r'C:\Users\Ispark\AppData\Roaming\TRAE SOLO CN\ModularData\ai-agent\vm\tools\node\node.exe'


def compile_vue(vue_path):
    """编译 Vue 模板，返回 (render_fn, static_fns_json, script_content, style_css)"""
    
    compile_js = os.path.join(BASE_DIR, '_c.js')
    with open(compile_js, 'w', encoding='utf-8') as f:
        f.write("""
var compiler = require('""" + VUE_COMPILER.replace('\\', '\\\\') + """');
var fs = require('fs');
var sfc = fs.readFileSync('""" + vue_path.replace('\\', '\\\\') + """', 'utf-8');

var parsed = compiler.parseComponent(sfc);
var templateContent = parsed.template ? parsed.template.content : '';
var scriptContent = parsed.script ? parsed.script.content : '';
var styleContent = parsed.styles && parsed.styles.length > 0
  ? parsed.styles.map(function(s){return s.content}).join('\\n')
  : '';

var compiled = compiler.compile(templateContent, { preserveWhitespace: false });

function b64(s) { return Buffer.from(s, 'utf-8').toString('base64'); }

console.log('R:' + b64(compiled.render));
console.log('S:' + b64(JSON.stringify(compiled.staticRenderFns)));
console.log('C:' + b64(scriptContent));
console.log('Y:' + b64(styleContent));
console.log('DONE');
""")
    
    r = subprocess.run([NODE_EXE, compile_js], capture_output=True, text=True, timeout=30)
    try: os.remove(compile_js)
    except: pass
    
    if r.returncode != 0:
        raise RuntimeError(f'Vue编译失败: {r.stderr}')
    
    render_b64 = static_b64 = script_b64 = style_b64 = ''
    for line in r.stdout.strip().split('\n'):
        line = line.strip()
        if line.startswith('R:'): render_b64 = line[2:]
        elif line.startswith('S:'): static_b64 = line[2:]
        elif line.startswith('C:'): script_b64 = line[2:]
        elif line.startswith('Y:'): style_b64 = line[2:]
    
    return (
        base64.b64decode(render_b64).decode('utf-8'),
        base64.b64decode(static_b64).decode('utf-8'),
        base64.b64decode(script_b64).decode('utf-8'),
        base64.b64decode(style_b64).decode('utf-8')
    )


def build_component(vue_path):
    render_fn, static_fns, script_content, style_css = compile_vue(vue_path)
    
    # 替换 export default 为 var 声明
    code = script_content.replace('export default __indexComponent', 'var __indexComponent = __indexComponent')
    
    # 如果还是 export default { 形式
    if 'var __indexComponent' not in code:
        code = code.replace('export default {', 'var __indexComponent = {')
    
    # 注入 render 和 staticRenderFns
    inject = '  render: function() {\n    ' + render_fn + '\n  },\n'
    inject += '  staticRenderFns: ' + static_fns + ',\n'
    
    if '  data: function()' in code:
        code = code.replace('  data: function()', inject + '  data: function()')
    elif '  data()' in code:
        code = code.replace('  data()', inject + '  data()')
    elif '  methods:' in code:
        code = code.replace('  methods:', inject + '  methods:')
    
    return code, style_css


def make_icon():
    return (b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
            b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xff\xff?'
            b'\x00\x05\xfe\x02\xfe\xa3\x00\x00\x00\x00IEND\xaeB`\x82')


def build():
    print(f'构建 {APP_NAME} v{VERSION} (ES5兼容版)')
    
    # 编译 Vue
    vue_path = os.path.join(SRC_DIR, 'pages', 'index', 'index.es5.vue')
    print('编译 Vue 模板...')
    comp_code, css = build_component(vue_path)
    print(f'  组件: {len(comp_code)} 字节')
    print(f'  CSS: {len(css)} 字节')
    
    # 读取 base-page 和 app.js
    with open(os.path.join(SRC_DIR, 'base-page.js'), 'r', encoding='utf-8') as f:
        base_js = f.read()
    with open(os.path.join(SRC_DIR, 'app.js'), 'r', encoding='utf-8') as f:
        app_js = f.read()
    
    # 构建 bundle
    parts = []
    parts.append(f'// ===== {APP_NAME} v{VERSION} =====')
    parts.append('')
    parts.append('// ===== BasePage =====')
    parts.append(base_js)
    parts.append('')
    parts.append('// ===== Index Component =====')
    parts.append(comp_code)
    parts.append('')
    parts.append("""// ===== Module Loader =====
var __bundleModules = {
  'pages/index/index.vue': function() { return __indexComponent; },
  './base-page.js': function() { return { BasePage: BasePage, default: BasePage }; }
};
globalThis.__loadModuleDefault = function(p) {
  var f = __bundleModules[p];
  if (f) return f();
  return null;
};
""")
    parts.append('')
    parts.append('// ===== App =====')
    
    app_mod = app_js.replace(
        "import { BasePage } from './base-page.js'",
        "// BasePage inlined"
    ).replace(
        "export default App",
        "globalThis.__app = App;"
    )
    parts.append(app_mod)
    
    bundle = '\n'.join(parts).encode('utf-8')
    print(f'app.js.bin: {len(bundle)} 字节')
    
    # 检查 ES6 语法
    es6_count = bundle.count(b'const ') + bundle.count(b'let ') + bundle.count(b'=>')
    print(f'ES6 标记数量: const+let+arrow = {es6_count}')
    
    # 图标
    icon = make_icon()
    
    # .so
    with open(CVI_SO_PATH, 'rb') as f:
        so = f.read()
    
    def md5(d): return hashlib.md5(d).hexdigest()
    
    manifest = {
        "appName": APP_NAME,
        "version": VERSION,
        "appid": APP_ID,
        "icon": ICON_NAME,
        "quickjs": {"version": "20200705", "bigNum": False},
        "cert": {
            "app.js.bin": {"size": len(bundle), "md5": md5(bundle)},
            ICON_NAME: {"size": len(icon), "md5": md5(icon)},
            "libs/libjsapi_bridge.so": {"size": len(so), "md5": md5(so)},
            "libs/cvi_bridge.so": {"size": len(so), "md5": md5(so)}
        }
    }
    manifest_bytes = json.dumps(manifest, indent=2, ensure_ascii=False).encode('utf-8')
    
    # 打包
    with zipfile.ZipFile(OUT_AMR, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('app.js.bin', bundle)
        z.writestr(ICON_NAME, icon)
        z.writestr('libs/libjsapi_bridge.so', so)
        z.writestr('libs/cvi_bridge.so', so)
        z.writestr('manifest.json', manifest_bytes)
    
    out_sz = os.path.getsize(OUT_AMR)
    print(f'\n输出: {OUT_AMR} ({out_sz/1024/1024:.2f} MB)')
    
    # 验证
    with zipfile.ZipFile(OUT_AMR, 'r') as z:
        m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
        for fname, fc in m['cert'].items():
            data = z.read(fname)
            assert len(data) == fc['size'], fname + ' size'
            assert md5(data) == fc['md5'], fname + ' md5'
    print('校验通过 ✓')
    print('完成!')


if __name__ == '__main__':
    build()
