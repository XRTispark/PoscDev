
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

    # 搜索所有方法名
    print('=== 方法名 ===')
    methods = re.findall(r'(?:async\s+)?(\w+)\s*\(', text)
    food_methods = [m for m in methods if any(kw in m.lower() for kw in ['shop', 'menu', 'cart', 'order', 'addr', 'food', 'spec', 'price', 'search', 'load', 'fetch', 'calc', 'pay', 'tag', 'pick', 'add', 'open', 'close', 'refresh', 'switch', 'choose', 'init', 'mount', 'event'])]
    seen = set()
    for m in food_methods:
        if m not in seen and len(m) > 2:
            seen.add(m)
            print(f'  {m}')

    # 搜索 SQL 语句
    print(f'\n=== SQL 语句 ===')
    sql_patterns = re.findall(r'(?:CREATE\s+TABLE|INSERT\s+INTO|SELECT\s+\w+|DELETE\s+FROM|UPDATE\s+\w+)[^;]*', text, re.IGNORECASE)
    for sql in sql_patterns[:15]:
        print(f'  {sql[:150]}')

    # 搜索配置项/常量
    print(f'\n=== 配置/常量 ===')
    consts = re.findall(r'(?:const|var|let)\s+(\w+)\s*=\s*[\'"`]([^\'"`]+)[\'"`]', text)
    for name, val in consts:
        if len(name) > 2 and len(val) > 2:
            print(f'  {name} = {val}')

    # 搜索 loli.tesbin.top 相关
    print(f'\n=== loli.tesbin.top 相关 ===')
    positions = [m.start() for m in re.finditer(r'loli\.tesbin\.top', text)]
    for pos in positions:
        start = max(0, pos - 80)
        end = min(len(text), pos + 80)
        print(f'  ...{text[start:end]}...')

    # 搜索 atom 名称（QuickJS bytecode 字符串）
    print(f'\n=== 页面组件名 ===')
    # 搜索 falcon-ui 组件定义
    page_defs = re.findall(r'(?:page|pageName|pageId|name)\s*[:=]\s*[\'"`]([^\'"`]+)[\'"`]', text)
    seen_p = set()
    for p in page_defs:
        if p not in seen_p and len(p) > 2:
            seen_p.add(p)
            print(f'  {p}')

    # 搜索店铺/商品相关
    print(f'\n=== 店铺/商品相关 ===')
    shop_kw = ['shopList', 'shopId', 'shopName', 'shopView', 'productId', 'productName', 'productPrice', 'spec', 'sku', 'min_price', 'shipping_fee', 'delivery_time', 'poi_id', 'region_id']
    for kw in shop_kw:
        if kw in text:
            pos = text.find(kw)
            start = max(0, pos - 40)
            end = min(len(text), pos + len(kw) + 60)
            print(f'  {kw}: ...{text[start:end]}...')

    # 搜索文件列表中的相关模块
    print(f'\n=== AMR 中的所有 JS 文件 ===')
    for fname in sorted(z.namelist()):
        if fname.endswith('.js') or fname.endswith('.js.bin'):
            info = z.getinfo(fname)
            print(f'  {fname}: {info.file_size} bytes')
