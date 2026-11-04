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

"""
构建 CVI 移植工具 .amr
使用 vue-template-compiler + node 编译模板
"""
import os
import sys
import json
import hashlib
import zipfile
import subprocess

APP_NAME = "CVI移植工具"
APP_ID = "8001799999999999"
VERSION = "1.0.0"
ICON_NAME = "ios_icon.png"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, 'src')
OUT_AMR = os.path.join(BASE_DIR, 'projects/cvi_port_tool.amr')

CVI_SO_PATH = 'libs/installed_cvi_original.so'
VUE_COMPILER = r'projects/browser-miniapp\node_modules\vue-template-compiler\index.js'
NODE_EXE = r'C:\Users\Ispark\AppData\Roaming\TRAE SOLO CN\ModularData\ai-agent\vm\tools\node\node.exe'


def js_str(s):
    """生成 JS 字符串字面量"""
    return json.dumps(s, ensure_ascii=False)


def compile_vue(vue_path):
    """用 vue-template-compiler 编译 .vue 文件"""
    
    # 构建 Node 脚本
    node_script = '''
var compiler = require('''' + VUE_COMPILER + '''');
var fs = require('fs');
var sfc = fs.readFileSync('''' + vue_path + '''', 'utf-8');

var parsed = compiler.parseComponent(sfc);
var templateContent = parsed.template ? parsed.template.content : '';
var scriptContent = parsed.script ? parsed.script.content : '';
var styleContent = parsed.styles && parsed.styles.length > 0 
  ? parsed.styles.map(function(s){return s.content}).join('\\n') 
  : '';

var compiled = compiler.compile(templateContent, {
  preserveWhitespace: false
});

// Base64 编码输出，避免换行和特殊字符问题
function b64(s) { return Buffer.from(s, 'utf-8').toString('base64'); }

console.log('RENDER:' + b64(compiled.render));
console.log('STATIC:' + b64(JSON.stringify(compiled.staticRenderFns)));
console.log('SCRIPT:' + b64(scriptContent));
console.log('STYLE:' + b64(styleContent));
console.log('DONE');
'''.replace("'''", "")  # 占位，实际用下面的方式
    
    # 用更可靠的方式构建脚本
    import base64
    
    compile_js = os.path.join(BASE_DIR, '_compile_vue.js')
    
    with open(compile_js, 'w', encoding='utf-8') as f:
        f.write(f"""
var compiler = require({js_str(VUE_COMPILER)});
var fs = require('fs');
var sfc = fs.readFileSync({js_str(vue_path)}, 'utf-8');

var parsed = compiler.parseComponent(sfc);
var templateContent = parsed.template ? parsed.template.content : '';
var scriptContent = parsed.script ? parsed.script.content : '';
var styleContent = parsed.styles && parsed.styles.length > 0
  ? parsed.styles.map(function(s){{return s.content}}).join('\\n')
  : '';

var compiled = compiler.compile(templateContent, {{
  preserveWhitespace: false
}});

function b64(s) {{ return Buffer.from(s, 'utf-8').toString('base64'); }}

console.log('RENDER:' + b64(compiled.render));
console.log('STATIC:' + b64(JSON.stringify(compiled.staticRenderFns)));
console.log('SCRIPT:' + b64(scriptContent));
console.log('STYLE:' + b64(styleContent));
console.log('DONE');
""")
    
    # 运行
    r = subprocess.run(
        [NODE_EXE, compile_js],
        capture_output=True, text=True, timeout=30
    )
    
    try:
        os.remove(compile_js)
    except:
        pass
    
    if r.returncode != 0:
        raise RuntimeError(f'Vue 编译失败: {r.stderr}')
    
    # 解析输出（Base64）
    render_b64 = ''
    static_b64 = ''
    script_b64 = ''
    style_b64 = ''
    
    for line in r.stdout.strip().split('\n'):
        line = line.strip()
        if line.startswith('RENDER:'):
            render_b64 = line[7:]
        elif line.startswith('STATIC:'):
            static_b64 = line[7:]
        elif line.startswith('SCRIPT:'):
            script_b64 = line[7:]
        elif line.startswith('STYLE:'):
            style_b64 = line[6:]
    
    render_fn = base64.b64decode(render_b64).decode('utf-8')
    static_fns = base64.b64decode(static_b64).decode('utf-8')
    script_content = base64.b64decode(script_b64).decode('utf-8')
    style_content = base64.b64decode(style_b64).decode('utf-8')
    
    return render_fn, static_fns, script_content, style_content


def build_component():
    """构建 index 页面组件"""
    
    vue_path = os.path.join(SRC_DIR, 'pages', 'index', 'index.vue')
    render_fn, static_fns, script_content, style_content = compile_vue(vue_path)
    
    # 将 script_content 中的 export default 替换为 var 声明
    component_code = script_content.replace('export default {', 'var __indexComponent = {')
    
    # 在组件对象中注入 render 和 staticRenderFns
    # 找到 "data()" 之前插入
    insert_code = '  render: function() {\n    ' + render_fn + '\n  },\n'
    insert_code += '  staticRenderFns: ' + static_fns + ',\n'
    
    if '  data()' in component_code:
        component_code = component_code.replace('  data()', insert_code + '  data()')
    elif '  methods:' in component_code:
        component_code = component_code.replace('  methods:', insert_code + '  methods:')
    
    return component_code, style_content


def make_icon():
    """生成图标"""
    return (b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
            b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xff\xff?'
            b'\x00\x05\xfe\x02\xfe\xa3\x00\x00\x00\x00IEND\xaeB`\x82')


def build():
    print(f'构建 {APP_NAME} v{VERSION}')
    print(f'appid: {APP_ID}')
    print()
    
    # 1. 编译 Vue 组件
    print('编译 Vue 模板...')
    component_code, style_css = build_component()
    print(f'✓ 组件编译完成 ({len(component_code)} 字节)')
    print(f'✓ CSS: {len(style_css)} 字节')
    
    # 2. 读取 base-page.js 和 app.js
    with open(os.path.join(SRC_DIR, 'base-page.js'), 'r', encoding='utf-8') as f:
        base_page_js = f.read()
    
    with open(os.path.join(SRC_DIR, 'app.js'), 'r', encoding='utf-8') as f:
        app_js = f.read()
    
    # 3. 构建 bundle
    bundle_parts = []
    bundle_parts.append(f'// ===== {APP_NAME} v{VERSION} =====')
    bundle_parts.append('')
    bundle_parts.append('// ===== BasePage =====')
    bundle_parts.append(base_page_js)
    bundle_parts.append('')
    bundle_parts.append('// ===== Index Page Component =====')
    bundle_parts.append(component_code)
    bundle_parts.append('')
    bundle_parts.append("""// ===== Module loader =====
var __bundleModules = {
  'pages/index/index.vue': function() { return __indexComponent; },
  './base-page.js': function() { return { BasePage: BasePage, default: BasePage }; }
};

globalThis.__loadModuleDefault = function(path) {
  var factory = __bundleModules[path];
  if (factory) return factory();
  return null;
};
""")
    bundle_parts.append('')
    bundle_parts.append('// ===== App =====')
    
    app_js_mod = app_js.replace(
        "import { BasePage } from './base-page.js'",
        "// BasePage inlined above"
    )
    app_js_mod = app_js_mod.replace(
        "export default App",
        "globalThis.__app = App;"
    )
    bundle_parts.append(app_js_mod)
    
    bundle = '\n'.join(bundle_parts)
    bundle_bytes = bundle.encode('utf-8')
    print(f'✓ app.js.bin: {len(bundle_bytes)} 字节')
    
    # 4. 图标
    icon_data = make_icon()
    print(f'✓ 图标: {len(icon_data)} 字节')
    
    # 5. CVI .so
    with open(CVI_SO_PATH, 'rb') as f:
        so_data = f.read()
    print(f'✓ libjsapi_bridge.so: {len(so_data)} 字节')
    
    # 6. manifest
    def md5(data):
        return hashlib.md5(data).hexdigest()
    
    manifest = {
        "appName": APP_NAME,
        "version": VERSION,
        "appid": APP_ID,
        "icon": ICON_NAME,
        "quickjs": {
            "version": "20200705",
            "bigNum": False
        },
        "cert": {
            "app.js.bin": {
                "size": len(bundle_bytes),
                "md5": md5(bundle_bytes)
            },
            ICON_NAME: {
                "size": len(icon_data),
                "md5": md5(icon_data)
            },
            "libs/libjsapi_bridge.so": {
                "size": len(so_data),
                "md5": md5(so_data)
            },
            "libs/cvi_bridge.so": {
                "size": len(so_data),
                "md5": md5(so_data)
            }
        }
    }
    manifest_bytes = json.dumps(manifest, indent=2, ensure_ascii=False).encode('utf-8')
    print(f'✓ manifest.json: {len(manifest_bytes)} 字节')
    
    # 7. 打包
    print(f'\n打包 {OUT_AMR}...')
    with zipfile.ZipFile(OUT_AMR, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('app.js.bin', bundle_bytes)
        z.writestr(ICON_NAME, icon_data)
        z.writestr('libs/libjsapi_bridge.so', so_data)
        z.writestr('libs/cvi_bridge.so', so_data)
        z.writestr('manifest.json', manifest_bytes)
    
    out_size = os.path.getsize(OUT_AMR)
    print(f'✓ 打包完成 ({out_size/1024/1024:.2f} MB)')
    
    # 8. 验证
    print('\n验证输出...')
    with zipfile.ZipFile(OUT_AMR, 'r') as z:
        names = z.namelist()
        print(f'  文件数: {len(names)}')
        for n in sorted(names):
            info = z.getinfo(n)
            print(f'    {n} ({info.file_size} bytes)')
        
        m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
        cert = m['cert']
        passed = 0
        for fname, fc in cert.items():
            data = z.read(fname)
            assert len(data) == fc['size'], f'{fname} size mismatch'
            assert md5(data) == fc['md5'], f'{fname} md5 mismatch'
            passed += 1
        
        print(f'  ✓ 全部 {passed} 个文件校验通过')
    
    print(f'\n✅ 构建成功!')
    print(f'   输出: {OUT_AMR}')
    return True


if __name__ == '__main__':
    success = build()
    sys.exit(0 if success else 1)
