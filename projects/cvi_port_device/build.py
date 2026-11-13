#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建「设备端 amr 移植工具」

打包内容：
  app.js.bin                 拼接后的单文件（纯 ES5 明文 JS，设备可直执行）
  ios_icon.png               图标
  libs/libjsapi_bridge.so    CVI 原生库（工具自己运行所需 + 作为移植源）
  libs/cvi_original.so       供用户选择的其他 CVI 库副本
  manifest.json              cert 校验信息

用法：
    python projects/cvi_port_device/build.py
    python projects/cvi_port_device/build.py --so libs/installed_cvi_original.so
"""
import argparse
import hashlib
import json
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))


def find_root(start):
    cur = start
    while True:
        if os.path.isdir(os.path.join(cur, '.git')):
            return cur
        parent = os.path.dirname(cur)
        if parent == cur:
            return start
        cur = parent


ROOT = find_root(HERE)
SRC = os.path.join(HERE, 'src')

APP_NAME = 'CVI移植工具'
APP_ID = '8001793132491307'
VERSION = '3.0.0'
ICON_NAME = 'ios_icon.png'

DEFAULT_SO = os.path.join(ROOT, 'libs', 'installed_cvi_spell.so')
OUT_AMR = os.path.join(HERE, 'cvi_port_device.%s.amr' % VERSION)


def md5(data):
    return hashlib.md5(data).hexdigest()


def read_text(path):
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()


def read_bytes(path):
    with open(path, 'rb') as f:
        return f.read()


def make_icon():
    """1x1 PNG：设备对过大的图标不友好，用最小合法 PNG 即可。"""
    return (b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01'
            b'\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xff\xff?'
            b'\x00\x05\xfe\x02\xfe\xa3\x00\x00\x00\x00IEND\xaeB`\x82')


def build_bundle():
    base_js = read_text(os.path.join(SRC, 'base_page_es5.js'))
    core_js = read_text(os.path.join(SRC, 'port_core.js'))
    page_js = read_text(os.path.join(SRC, 'index_page.js'))
    app_js = read_text(os.path.join(SRC, 'app_entry_es5.js'))
    css = read_text(os.path.join(SRC, 'styles.css'))
    css_escaped = css.replace('\\', '\\\\').replace("'", "\\'").replace('\r\n', '\n').replace('\n', '\\n')

    parts = [
        '// ===== CVI Port Device Tool - ES5 Single Bundle =====',
        '// $falcon and bridge are provided by device runtime - NOT mocked',
        '// All code is ES5 (prototype inheritance, no class/extends/arrow)',
        '',
        '// ===== BasePage =====',
        base_js,
        '',
        '// ===== Port Core (scan / analyze / port) =====',
        core_js,
        '',
        '// ===== Page Component =====',
        page_js,
        '',
        '// ===== Inline CSS =====',
        "var __pageCSS = '%s';" % css_escaped,
        '',
        '// ===== App Entry =====',
        app_js,
        '',
        '// ===== Module Loader =====',
        'var __bundleModules = {',
        "  'pages/index/index.vue': function() { return { default: __indexComponent }; },",
        "  './base-page.js': function() { return { BasePage: BasePage, default: BasePage }; }",
        '};',
        'function __loadModule(path) {',
        '  var f = __bundleModules[path];',
        '  return f ? f() : null;',
        '}',
        '',
        '// ===== CSS injection =====',
        'try {',
        '  if (typeof $falcon !== "undefined") {',
        '    if ($falcon.addStyle) $falcon.addStyle(__pageCSS);',
        '    else if ($falcon.injectStyle) $falcon.injectStyle(__pageCSS);',
        '  }',
        '} catch (e) { console.log("css inject failed: " + e); }',
        '',
        '// ===== Export =====',
        'try {',
        '  if (typeof module !== "undefined" && module.exports) {',
        '    module.exports = App;',
        '    module.exports.default = App;',
        '  }',
        '} catch (e) {}',
    ]
    return '\n'.join(parts).encode('utf-8')


def check_es5(text, label):
    """粗检 ES6+ 语法，设备 QuickJS 支持有限，提前发现。"""
    import re
    problems = []
    patterns = [
        (r'\bclass\s+\w+', 'class 声明'),
        (r'\bextends\s+', 'extends'),
        (r'=>', '箭头函数'),
        (r'\b(let|const)\s+\w+\s*=', 'let/const'),
        (r'\bimport\s+.+\s+from\b', 'import'),
        (r'\bexport\s+(default|const|function)\b', 'export'),
        (r'`[^`]*`', '模板字符串'),
        (r'\basync\s+function', 'async function'),
        (r'\bawait\s+', 'await'),
    ]
    for pat, desc in patterns:
        for m in re.finditer(pat, text):
            line = text[:m.start()].count('\n') + 1
            problems.append('  %s:%d  %s' % (label, line, desc))
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--so', default=DEFAULT_SO, help='用作移植源与自身运行时的 CVI 原生库')
    args = ap.parse_args()

    so_path = args.so
    if not os.path.isabs(so_path):
        so_path = os.path.join(ROOT, so_path)
    if not os.path.exists(so_path):
        print('ERROR: 找不到原生库: %s' % so_path)
        return 1

    print('=' * 62)
    print('构建 %s v%s' % (APP_NAME, VERSION))
    print('=' * 62)

    bundle = build_bundle()
    print('app.js.bin  %d bytes' % len(bundle))

    problems = check_es5(bundle.decode('utf-8'), 'app.js.bin')
    if problems:
        print('\n发现非 ES5 语法（设备可能无法解析）：')
        for p in problems[:20]:
            print(p)
        print('共 %d 处\n' % len(problems))
    else:
        print('ES5 检查: 通过')

    icon = make_icon()
    so_data = read_bytes(so_path)
    print('CVI 库      %s (%d bytes)' % (os.path.basename(so_path), len(so_data)))

    manifest = {
        'appName': APP_NAME,
        'version': VERSION,
        'appid': APP_ID,
        'icon': ICON_NAME,
        'quickjs': {'version': '20200705', 'bigNum': False},
        'cert': {
            'app.js.bin': {'size': len(bundle), 'md5': md5(bundle)},
            ICON_NAME: {'size': len(icon), 'md5': md5(icon)},
            'libs/libjsapi_bridge.so': {'size': len(so_data), 'md5': md5(so_data)},
        },
    }
    manifest_bytes = json.dumps(manifest, indent=2, ensure_ascii=False).encode('utf-8')

    if os.path.exists(OUT_AMR):
        os.remove(OUT_AMR)
    with zipfile.ZipFile(OUT_AMR, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('app.js.bin', bundle)
        z.writestr(ICON_NAME, icon)
        z.writestr('libs/libjsapi_bridge.so', so_data)
        z.writestr('manifest.json', manifest_bytes)

    # 验证
    with zipfile.ZipFile(OUT_AMR) as z:
        names = z.namelist()
        m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
        bad = []
        for fname, c in m['cert'].items():
            if fname not in names:
                bad.append(fname + ' (缺失)')
                continue
            d = z.read(fname)
            if len(d) != c['size'] or md5(d) != c['md5']:
                bad.append(fname)
        crc = z.testzip()

    size_mb = os.path.getsize(OUT_AMR) / 1024 / 1024
    print('\n输出: %s  (%.2f MB)' % (OUT_AMR, size_mb))
    print('条目: %d   CRC: %s' % (len(names), crc or 'OK'))
    print('校验: %s' % ('全部 %d 项通过' % len(m['cert']) if not bad else '失败: %s' % bad))
    print('=' * 62)
    print('\n安装：')
    print('  adb push "%s" /tmp/tool_install.amr' % OUT_AMR)
    print('  adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/tool_install.amr"')
    return 0


if __name__ == '__main__':
    sys.exit(main())
