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
使用编译器的 direct_build 模式构建 CVI 移植工具
（绕过 tkinter，直接调用核心编译函数）
"""
import os
import sys
import json
import hashlib
import zipfile

# 配置
APP_NAME = "CVI移植工具"
APP_ID = "8001799999999999"
VERSION = "1.0.0"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SRC_DIR = os.path.join(BASE_DIR, 'src')
OUT_DIR = BASE_DIR
OUT_AMR = os.path.join(OUT_DIR, 'projects/cvi_port_tool.amr')

# CVI .so 路径
CVI_SO_PATH = 'libs/installed_cvi_original.so'


def compile_vue(vue_path):
    """简易 Vue 模板编译
    由于没有 vue-template-compiler，我们用极简方案：
    提取 template 部分的结构信息，手动构建 render 函数
    """
    with open(vue_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 提取 script 部分
    script_start = content.find('<script>')
    script_end = content.find('</script>')
    script_content = content[script_start + 8:script_end].strip()
    
    # 提取 template 部分（用于参考，实际渲染用 CSS + 绝对定位）
    template_start = content.find('<template>')
    template_end = content.find('</template>')
    template_content = content[template_start + 10:template_end].strip()
    
    # 提取 style 部分
    style_start = content.find('<style')
    style_end = content.find('</style>')
    style_content = ''
    if style_start >= 0 and style_end >= 0:
        # 找到 > 之后的内容
        gt_idx = content.find('>', style_start)
        if gt_idx >= 0:
            style_content = content[gt_idx + 1:style_end].strip()
    
    # 提取 script 中的 export default
    export_idx = script_content.find('export default {')
    if export_idx < 0:
        raise ValueError('找不到 export default')
    
    # 构建组件代码
    # 由于没有 vue-template-compiler，我们用一种 hack 方式：
    # 将 template 作为字符串嵌入，运行时用 innerHTML 方式渲染
    # 但 falcon 不支持 innerHTML...
    
    # 最简单的方式：保留 script 逻辑，template 用代码生成
    # 实际上，对于词典笔的简单界面，我们可以手写 render 函数
    
    # 这里我们直接返回 script 部分，让编译器的 direct_build 处理
    # template 我们用一个简化的方案：用 div 嵌套 + text 元素模拟
    
    # 先简单处理：只取 script 部分，组件对象里去掉 render
    component_code = script_content.replace('export default {', 'var __indexComponent = {')
    
    # 去掉前面的 import
    lines = component_code.split('\n')
    new_lines = []
    found_component = False
    for line in lines:
        if 'var __indexComponent' in line:
            found_component = True
        if found_component:
            new_lines.append(line)
    
    return '\n'.join(new_lines), template_content, style_content


def build_bundle():
    """构建 app.js.bin bundle"""
    
    # 读取 base-page.js
    with open(os.path.join(SRC_DIR, 'base-page.js'), 'r', encoding='utf-8') as f:
        base_page_js = f.read()
    
    # 读取 app.js
    with open(os.path.join(SRC_DIR, 'app.js'), 'r', encoding='utf-8') as f:
        app_js = f.read()
    
    # 编译 Vue 组件
    vue_path = os.path.join(SRC_DIR, 'pages', 'index', 'index.vue')
    component_js, template_html, style_css = compile_vue(vue_path)
    
    # 组合 bundle
    bundle = """// ===== CVI Port Tool - direct build =====

// ===== BasePage =====
"""
    bundle += base_page_js
    bundle += """

// ===== Index Component =====
"""
    bundle += component_js
    bundle += """

// ===== Module loader =====
var __bundleModules = {
  'pages/index/index.vue': function() { return __indexComponent; },
  './base-page.js': function() { return { BasePage: BasePage, default: BasePage }; }
};

globalThis.__loadModuleDefault = function(path) {
  var factory = __bundleModules[path];
  if (factory) return factory();
  return null;
};

// ===== App =====
"""
    
    # 处理 app.js
    app_js_mod = app_js.replace(
        "import { BasePage } from './base-page.js'",
        "// BasePage inlined"
    )
    app_js_mod = app_js_mod.replace(
        "export default App",
        "globalThis.__app = App;"
    )
    bundle += app_js_mod
    bundle += "\n"
    
    return bundle.encode('utf-8')


def make_icon():
    """生成 1x1 PNG 图标"""
    return (b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
            b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xff\xff?'
            b'\x00\x05\xfe\x02\xfe\xa3\x00\x00\x00\x00IEND\xaeB`\x82')


def build():
    print(f'构建 {APP_NAME} v{VERSION}')
    print(f'appid: {APP_ID}')
    print()
    
    # 1. bundle
    bundle = build_bundle()
    print(f'✓ app.js.bin: {len(bundle)} 字节')
    
    # 2. 图标
    icon_data = make_icon()
    icon_name = 'ios_icon.png'
    print(f'✓ 图标: {len(icon_data)} 字节')
    
    # 3. CVI 运行时 .so
    with open(CVI_SO_PATH, 'rb') as f:
        so_data = f.read()
    print(f'✓ libjsapi_bridge.so: {len(so_data)} 字节')
    
    # 4. 工具用 cvi_bridge.so（和运行时库相同文件）
    # 应用启动时会复制到工作目录
    
    # 5. manifest
    def md5(data):
        return hashlib.md5(data).hexdigest()
    
    manifest = {
        "appName": APP_NAME,
        "version": VERSION,
        "appid": APP_ID,
        "icon": icon_name,
        "quickjs": {
            "version": "20200705",
            "bigNum": False
        },
        "cert": {
            "app.js.bin": {
                "size": len(bundle),
                "md5": md5(bundle)
            },
            icon_name: {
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
    
    # 6. 打包
    print(f'\n打包 {OUT_AMR}...')
    with zipfile.ZipFile(OUT_AMR, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('app.js.bin', bundle)
        z.writestr(icon_name, icon_data)
        z.writestr('libs/libjsapi_bridge.so', so_data)
        z.writestr('libs/cvi_bridge.so', so_data)
        z.writestr('manifest.json', manifest_bytes)
    
    out_size = os.path.getsize(OUT_AMR)
    print(f'✓ 打包完成 ({out_size/1024/1024:.2f} MB)')
    
    # 7. 验证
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
