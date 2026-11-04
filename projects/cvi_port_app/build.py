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
使用 direct build 模式（纯 JS 源码，无需字节码编译）
"""
import os
import sys
import json
import hashlib
import zipfile
import struct
import zlib

APP_NAME = "CVI移植工具"
APP_ID = "8001799999999999"
VERSION = "1.0.0"
ICON_NAME = "ios_icon.png"

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_AMR = os.path.join(BASE_DIR, 'projects/cvi_port_tool.amr')


def make_icon():
    """生成图标 PNG (64x64 红色渐变)"""
    # 简单的 64x64 红色图标
    w, h = 64, 64
    raw_rows = []
    for y in range(h):
        row = b'\x00'  # filter byte
        for x in range(w):
            # 红色渐变 + 白色边框
            border = 4
            if x < border or x >= w - border or y < border or y >= h - border:
                row += bytes([255, 255, 255])  # white
            else:
                # 红色渐变
                t = y / h
                r = int(233 - t * 50)
                g = int(69 + t * 30)
                b = int(96 + t * 40)
                row += bytes([r, g, b])
        raw_rows.append(row)
    
    raw = b''.join(raw_rows)
    compressed = zlib.compress(raw, 9)
    
    def chunk(ctype, data):
        c = ctype + data
        crc = zlib.crc32(c) & 0xffffffff
        return struct.pack('>I', len(data)) + c + struct.pack('>I', crc)
    
    sig = b'\x89PNG\r\n\x1a\n'
    ihdr = struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)
    
    png = sig + chunk(b'IHDR', ihdr) + chunk(b'IDAT', compressed) + chunk(b'IEND', b'')
    return png


def read_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


def build_bundle():
    """构建 app.js.bin bundle"""
    
    base_page_js = read_file(os.path.join(BASE_DIR, 'src', 'base-page.js'))
    app_js = read_file(os.path.join(BASE_DIR, 'src', 'app.js'))
    index_vue_js = build_index_component()
    
    bundle = "// ===== CVI Port Tool - direct build =====\n\n"
    
    # BasePage
    bundle += "// ===== BasePage =====\n"
    bundle += base_page_js
    bundle += "\n\n"
    
    # Index component
    bundle += "// ===== Index Page Component =====\n"
    bundle += index_vue_js
    bundle += "\n\n"
    
    # Module loader
    bundle += """// ===== Module loader =====
var __bundleModules = {
  'pages/index/index.vue': function() { return __indexComponent; },
  './base-page.js': function() { return { BasePage: BasePage, default: BasePage }; }
};

globalThis.__loadModuleDefault = function(path) {
  var factory = __bundleModules[path];
  if (factory) return factory();
  return null;
};

"""
    
    # App class
    app_js_mod = app_js.replace(
        "import { BasePage } from './base-page.js'", 
        "// BasePage already defined in bundle"
    )
    app_js_mod = app_js_mod.replace(
        "export default App", 
        "globalThis.__app = App;"
    )
    bundle += "// ===== App =====\n"
    bundle += app_js_mod
    bundle += "\n"
    
    return bundle.encode('utf-8')


def build_index_component():
    """将 Vue 组件逻辑转为 JS 对象形式"""
    
    vue_path = os.path.join(BASE_DIR, 'src', 'pages', 'index', 'index.vue')
    content = read_file(vue_path)
    
    # 提取 script 部分
    script_start = content.find('<script>')
    script_end = content.find('</script>')
    script_content = content[script_start + 8:script_end].strip()
    
    # 提取用户代码部分（去掉 import，保留 export default 里的内容）
    # 找到 export default 到最后的部分
    export_idx = script_content.find('export default {')
    if export_idx >= 0:
        # 把 export default 替换为 var __indexComponent = 
        component_code = script_content.replace(
            'export default {', 
            'var __indexComponent = {'
        )
        # 去掉前面的 import 和函数定义（它们在 bundle 里不需要）
        # 找到 var __indexComponent 的位置
        comp_start = component_code.find('var __indexComponent = {')
        # 去掉前面所有 import 语句
        lines = component_code.split('\n')
        new_lines = []
        found_component = False
        in_comment = False
        for line in lines:
            stripped = line.strip()
            if stripped.startswith('var __indexComponent'):
                found_component = True
            if found_component:
                new_lines.append(line)
        
        component_code = '\n'.join(new_lines)
    else:
        component_code = 'var __indexComponent = {};\n'
    
    return component_code


def build():
    print(f'构建 {APP_NAME} v{VERSION}')
    print(f'appid: {APP_ID}')
    print()
    
    # 1. 构建 bundle
    bundle = build_bundle()
    print(f'✓ app.js.bin: {len(bundle)} 字节')
    
    # 2. 图标
    icon_data = make_icon()
    print(f'✓ 图标: {len(icon_data)} 字节')
    
    # 3. CVI .so (运行时库)
    so_path = 'libs/installed_cvi_original.so'
    with open(so_path, 'rb') as f:
        so_data = f.read()
    print(f'✓ libjsapi_bridge.so: {len(so_data)} 字节')
    
    # 4. 工具用的 CVI .so (放在 libs/cvi_bridge.so 作为资源)
    # 注意: 这个和运行时库是同一个文件，但用途不同
    # 运行时库叫 libjsapi_bridge.so (系统加载)
    # 工具文件叫 cvi_bridge.so (应用内资源，用于替换)
    
    # 5. manifest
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
                "size": len(bundle),
                "md5": md5(bundle)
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
    
    # 6. 打包
    print(f'\n打包 {OUT_AMR}...')
    with zipfile.ZipFile(OUT_AMR, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('app.js.bin', bundle)
        z.writestr(ICON_NAME, icon_data)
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
        assert m['appName'] == APP_NAME
        assert m['appid'] == APP_ID
        assert m['version'] == VERSION
        
        cert = m['cert']
        passed = 0
        failed = []
        for fname, fc in cert.items():
            if fname not in names:
                failed.append(f'{fname} (缺失)')
                continue
            data = z.read(fname)
            if len(data) != fc['size'] or md5(data) != fc['md5']:
                failed.append(fname)
            else:
                passed += 1
        
        if failed:
            print(f'  ✗ 校验失败: {len(failed)} 个')
            for f in failed:
                print(f'    - {f}')
            return False
        else:
            print(f'  ✓ 全部 {passed} 个文件校验通过')
    
    print(f'\n✅ 构建成功!')
    print(f'   输出: {OUT_AMR}')
    print(f'   大小: {out_size/1024/1024:.2f} MB')
    return True


if __name__ == '__main__':
    success = build()
    sys.exit(0 if success else 1)
