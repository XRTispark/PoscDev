
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import re

def extract_strings(path, min_len=4):
    with open(path, 'rb') as f:
        data = f.read()
    strings = []
    current = []
    for b in data:
        if 32 <= b < 127:
            current.append(chr(b))
        else:
            if len(current) >= min_len:
                strings.append(''.join(current))
            current = []
    if len(current) >= min_len:
        strings.append(''.join(current))
    return strings

# 提取 CVI .so 的字符串
print('=== 读取 CVI .so ===')
cvi_strings = extract_strings('libs/installed_cvi_original.so', 5)
cvi_set = set(cvi_strings)

# 提取 RK 版 .so 的字符串（从 bixia-qq 中提取）
import zipfile
with zipfile.ZipFile('releases/x7p/bixia-qq-rk-0.1.0.amr', 'r') as z:
    rk_so_data = z.read('libs/libjsapi_bridge.so')

with open('_tmp_rk_so.so', 'wb') as f:
    f.write(rk_so_data)

print('=== 读取 RK .so ===')
rk_strings = extract_strings('_tmp_rk_so.so', 5)
rk_set = set(rk_strings)

# 找 JSAPI 相关的模块名（常见模式）
print('\n=== JSAPI 模块对比 ===')

# 搜索常见的 JSAPI 模块名模式
jsapi_patterns = [
    'Device', 'device',
    'Identity', 'identity',
    'System', 'system',
    'Network', 'network',
    'WebSocket', 'websocket',
    'Fetch', 'fetch',
    'Native', 'native',
    'Bridge', 'bridge',
    'jsapi', 'JSAPI',
    'falcon',
    'register', 'Register',
    'serial', 'Serial',
    'credential', 'Credential',
]

print('\n--- RK 版中包含的 JSAPI 相关字符串 ---')
rk_jsapi = set()
for s in sorted(rk_set):
    for pat in jsapi_patterns:
        if pat.lower() in s.lower():
            rk_jsapi.add(s)
            break
for s in sorted(rk_jsapi)[:80]:
    print(f'  {s}')

print('\n--- CVI 版中包含的 JSAPI 相关字符串 ---')
cvi_jsapi = set()
for s in sorted(cvi_set):
    for pat in jsapi_patterns:
        if pat.lower() in s.lower():
            cvi_jsapi.add(s)
            break
for s in sorted(cvi_jsapi)[:80]:
    print(f'  {s}')

print('\n--- 仅在 RK 版中有的 ---')
rk_only = rk_jsapi - cvi_jsapi
for s in sorted(rk_only):
    print(f'  {s}')

print('\n--- 仅在 CVI 版中有的 ---')
cvi_only = cvi_jsapi - rk_jsapi
for s in sorted(cvi_only)[:50]:
    print(f'  {s}')

import os
os.remove('_tmp_rk_so.so')
