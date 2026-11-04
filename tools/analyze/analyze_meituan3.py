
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

amr_path = 'releases/x7p/loli_v1.13.38.amr'

with zipfile.ZipFile(amr_path, 'r') as z:
    data = z.read('apps_foods.js.bin')
    text = data.decode('utf-8', errors='replace')

    # 提取所有可读字符串（长度 >= 3）
    # QuickJS bytecode 中字符串是连续的可读片段
    readable = re.findall(r'[\x20-\x7e]{4,}', text)
    
    # 过滤出有意义的词
    meaningful = []
    for s in readable:
        s = s.strip()
        if len(s) >= 4 and not s.startswith('\\x') and not all(c in '0123456789' for c in s):
            meaningful.append(s)

    # 去重并分类
    seen = set()
    unique = []
    for s in meaningful:
        if s not in seen:
            seen.add(s)
            unique.append(s)

    # 按类别分组输出
    print('=== UI 相关 ===')
    for s in unique:
        if any(kw in s.lower() for kw in ['div', 'text', 'image', 'scroll', 'button', 'input', 'sheet', 'modal', 'dialog', 'popup', 'toast', 'loading', 'refresh', 'pull', 'back', 'close', 'open']):
            print(f'  {s}')

    print('\n=== 美团 API/URL ===')
    for s in unique:
        if any(kw in s.lower() for kw in ['meituan', 'waimai', 'http', 'url', 'api', 'fetch']):
            print(f'  {s}')

    print('\n=== 店铺/商品 ===')
    for s in unique:
        if any(kw in s.lower() for kw in ['shop', 'menu', 'product', 'sku', 'spec', 'price', 'origin', 'tag', 'category', 'list', 'detail']):
            print(f'  {s}')

    print('\n=== 购物车/订单 ===')
    for s in unique:
        if any(kw in s.lower() for kw in ['cart', 'order', 'count', 'total', 'confirm', 'submit', 'pay', 'checkout', 'calc']):
            print(f'  {s}')

    print('\n=== 地址/定位 ===')
    for s in unique:
        if any(kw in s.lower() for kw in ['addr', 'location', 'lat', 'lng', 'region', 'city', 'area', 'deliver', 'shipping', 'distance']):
            print(f'  {s}')

    print('\n=== 搜索/建议 ===')
    for s in unique:
        if any(kw in s.lower() for kw in ['search', 'keyword', 'suggest', 'input', 'type', 'filter']):
            print(f'  {s}')

    print('\n=== 数据/存储 ===')
    for s in unique:
        if any(kw in s.lower() for kw in ['data', 'store', 'cache', 'local', 'save', 'load', 'init', 'bridge', 'event', 'parse']):
            print(f'  {s}')

    print('\n=== 样式/CSS ===')
    for s in unique:
        if any(kw in s.lower() for kw in ['color', 'size', 'width', 'height', 'padding', 'margin', 'border', 'flex', 'font', 'background', 'zindex', 'align']):
            if len(s) < 80:
                print(f'  {s}')

    print('\n=== 其他功能 ===')
    for s in unique:
        if any(kw in s.lower() for kw in ['login', 'token', 'auth', 'cookie', 'session', 'user', 'info', 'setting', 'config']):
            print(f'  {s}')
