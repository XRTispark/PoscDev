
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import zipfile, json, re

amr_path = 'releases/x7p/loli_v1.13.38.amr'

with zipfile.ZipFile(amr_path, 'r') as z:
    # 读取 manifest 获取信息
    manifest = json.loads(z.read('manifest.json').decode('utf-8-sig'))
    print(f'appName: {manifest["appName"]}')
    print(f'version: {manifest["version"]}')
    print(f'appid: {manifest["appid"]}')

    # 读取 apps_foods.js.bin
    data = z.read('apps_foods.js.bin')
    print(f'\n=== apps_foods.js.bin ===')
    print(f'大小: {len(data)} bytes ({len(data)/1024:.2f} KB)')

    # 尝试解码为文本
    text = data.decode('utf-8', errors='replace')

    # 搜索所有 URL
    urls = re.findall(r'https?://[^\s\'"`<>]+', text)
    print(f'\n=== URL 列表 ({len(urls)} 个) ===')
    seen = set()
    for url in urls:
        if url not in seen:
            seen.add(url)
            print(f'  {url}')

    # 搜索美团相关关键词
    print(f'\n=== 美团相关关键词 ===')
    keywords = ['meituan', 'waimai', '美团', '外卖', 'food', 'restaurant', 'menu', 'order', 'cart', 'address', 'location', 'delivery', 'payment', 'coupon', 'discount']
    for kw in keywords:
        # 不区分大小写搜索
        positions = [m.start() for m in re.finditer(re.escape(kw), text, re.IGNORECASE)]
        if positions:
            print(f'  {kw}: {len(positions)} 处')

            # 显示第一次出现的上下文
            pos = positions[0]
            start = max(0, pos - 60)
            end = min(len(text), pos + len(kw) + 80)
            context = text[start:end].replace('\n', ' ').replace('\r', ' ')
            print(f'    首次: ...{context}...')

    # 搜索函数/模块定义
    print(f'\n=== 函数/模块定义 ===')
    # 搜索 module/exports/define 等
    patterns = [
        r'(?:var|let|const)\s+(\w*(?:food|mt|waimai|meituan|restaurant|order|cart)\w*)',
        r'(?:function)\s+(\w*(?:food|mt|waimai|meituan|restaurant|order|cart)\w*)',
        r'define\s*\(\s*[\'"]([^\'\"]*)[\'"]',
    ]
    for pat in patterns:
        matches = re.findall(pat, text, re.IGNORECASE)
        if matches:
            seen_m = set()
            for m in matches:
                if m not in seen_m:
                    seen_m.add(m)
                    print(f'  {pat[:30]}...: {m}')

    # 搜索 div/text/image 组件（falcon-ui）
    print(f'\n=== UI 组件使用 ===')
    for tag in ['div', 'text', 'image', 'scroll', 'button', 'input']:
        count = len(re.findall(f'<{tag}', text, re.IGNORECASE))
        if count > 0:
            print(f'  <{tag}>: {count} 次')

    # 搜索页面路由
    print(f'\n=== 页面/路由 ===')
    routes = re.findall(r'(?:page|route|path|url)\s*[:=]\s*[\'"`]([^\'"`]+)[\'"`]', text, re.IGNORECASE)
    if routes:
        seen_r = set()
        for r in routes:
            if r not in seen_r and len(r) > 2:
                seen_r.add(r)
                print(f'  {r}')

    # 搜索 API 调用
    print(f'\n=== API 调用 ===')
    api_calls = re.findall(r'(?:fetch|request|ajax|http)\s*\(\s*[\'"`]([^\'"`]+)[\'"`]', text, re.IGNORECASE)
    if api_calls:
        for a in set(api_calls):
            print(f'  {a}')

    # 搜索 localStorage/数据库
    print(f'\n=== 数据存储 ===')
    storage_kw = ['localStorage', 'sessionStorage', 'DatasBridge', 'database', 'SQLite', 'INSERT', 'SELECT', 'CREATE TABLE']
    for kw in storage_kw:
        if kw.lower() in text.lower():
            print(f'  {kw}: 存在')
