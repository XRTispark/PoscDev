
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
    # === 1. device-runtime ===
    print('=== device-runtime 字符串提取 ===')
    data = z.read('device-runtime-b12116de.js.bin')
    strings = []
    current = []
    for b in data:
        if 32 <= b < 127:
            current.append(chr(b))
        else:
            if len(current) >= 3:
                strings.append(''.join(current))
            current = []
    if len(current) >= 3:
        strings.append(''.join(current))

    meaningful = sorted(set(s for s in strings if any(c.isalpha() for c in s) and len(s) >= 3))
    for s in meaningful:
        print(f'  {s}')

    # === 2. index.js 错误常量 ===
    print('\n\n=== index.js 错误常量 ===')
    index_data = z.read('index.js.bin')
    index_strings = []
    current = []
    for b in index_data:
        if 32 <= b < 127:
            current.append(chr(b))
        else:
            if len(current) >= 6:
                index_strings.append(''.join(current))
            current = []
    if len(current) >= 6:
        index_strings.append(''.join(current))

    error_consts = [s for s in index_strings if re.match(r'^[A-Z_]{6,}$', s) and '_' in s]
    for c in sorted(set(error_consts)):
        print(f'  {c}')

    # === 3. cloud-api API 路径 ===
    print('\n\n=== cloud-api 中的 API 路径 ===')
    cloud_data = z.read('cloud-api-69f4412e.js.bin')
    cloud_strings = []
    current = []
    for b in cloud_data:
        if 32 <= b < 127:
            current.append(chr(b))
        else:
            if len(current) >= 4:
                cloud_strings.append(''.join(current))
            current = []
    if len(current) >= 4:
        cloud_strings.append(''.join(current))

    path_like = [s for s in cloud_strings if '/' in s and ('api' in s.lower() or 'device' in s.lower())]
    for p in sorted(set(path_like)):
        print(f'  {p}')

    # === 4. service.js 中的错误消息 ===
    print('\n\n=== service.js 中的错误消息 ===')
    svc_data = z.read('service.js.bin')
    # 搜索中文
    for encoding in ['utf-8']:
        idx = 0
        while True:
            target = '设备身份'.encode(encoding)
            idx = svc_data.find(target, idx)
            if idx < 0:
                break
            start = max(0, idx - 50)
            end = min(len(svc_data), idx + 200)
            context = svc_data[start:end].decode('utf-8', errors='replace')
            print(f'  at offset {idx}:')
            print(f'    {context[:300]}')
            idx += len(target)
