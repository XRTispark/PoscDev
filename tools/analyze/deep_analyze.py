
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import zipfile, re

amr_path = 'releases/x7p/bixia-qq-rk-0.1.0.amr'

with zipfile.ZipFile(amr_path, 'r') as z:
    # 从 index.js 中提取更多错误信息和流程相关字符串
    print('=== index.js 详细字符串分析 ===')
    data = z.read('index.js.bin')

    # 提取所有长度 >= 8 的可打印字符串
    strings = []
    current = []
    for b in data:
        if 32 <= b < 127:
            current.append(chr(b))
        else:
            if len(current) >= 8:
                strings.append(''.join(current))
            current = []
    if len(current) >= 8:
        strings.append(''.join(current))

    # 过滤出有意义的字符串
    meaningful = [s for s in set(strings) if any(c.isalpha() for c in s)]

    # 分类
    categories = {
        '错误/状态常量': [s for s in meaningful if re.match(r'^[A-Z_]{8,}$', s) and '_' in s],
        'URL/路径': [s for s in meaningful if '/' in s and ('http' in s.lower() or 'api' in s.lower() or 'ws' in s.lower())],
        'Native/Bridge': [s for s in meaningful if 'native' in s.lower() or 'bridge' in s.lower() or 'jsapi' in s.lower()],
        'Device/Identity': [s for s in meaningful if 'device' in s.lower() or 'identity' in s.lower() or 'token' in s.lower() or 'serial' in s.lower()],
        'QQ/Bot': [s for s in meaningful if 'qq' in s.lower() or 'bot' in s.lower() or 'napcat' in s.lower() or 'onebot' in s.lower()],
        '页面/路由': [s for s in meaningful if 'page' in s.lower() or 'nav' in s.lower() or 'route' in s.lower() or 'login' in s.lower() or 'service' in s.lower()],
    }

    for cat, items in categories.items():
        if items:
            print(f'\n[{cat}]')
            for s in sorted(items)[:30]:
                print(f'  {s}')

    # 从 login.js 中提取
    print('\n\n=== login.js 字符串 ===')
    login_data = z.read('login.js.bin')
    login_strings = []
    current = []
    for b in login_data:
        if 32 <= b < 127:
            current.append(chr(b))
        else:
            if len(current) >= 6:
                login_strings.append(''.join(current))
            current = []
    if len(current) >= 6:
        login_strings.append(''.join(current))

    for s in sorted(set(login_strings)):
        if any(c.isalpha() for c in s):
            print(f'  {s}')

    # 从 service.js 中提取
    print('\n\n=== service.js 字符串 ===')
    svc_data = z.read('service.js.bin')
    svc_strings = []
    current = []
    for b in svc_data:
        if 32 <= b < 127:
            current.append(chr(b))
        else:
            if len(current) >= 6:
                svc_strings.append(''.join(current))
            current = []
    if len(current) >= 6:
        svc_strings.append(''.join(current))

    for s in sorted(set(svc_strings)):
        if any(c.isalpha() for c in s) and len(s) >= 8:
            print(f'  {s}')
