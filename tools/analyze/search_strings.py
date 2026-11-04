
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import zipfile

# 1. 在 CVI .so 中搜索错误相关字符串
print('=== 在 CVI .so 中搜索 ===')
with open('libs/installed_cvi_original.so', 'rb') as f:
    so_data = f.read()

phrases = [
    'NATIVE BRIDGE',
    'native bridge',
    '设备身份',
    '身份模块',
    '未绑定',
    'bind',
    'identity',
    'deviceId',
    'device_id',
]

for phrase in phrases:
    for encoding in ['utf-8', 'gbk', 'gb2312']:
        try:
            encoded = phrase.encode(encoding)
            break
        except:
            continue
    idx = so_data.find(encoded)
    if idx >= 0:
        start = max(0, idx - 60)
        end = min(len(so_data), idx + 120)
        context = so_data[start:end]
        printable = ''.join(chr(b) if 32 <= b < 127 else '.' for b in context)
        print(f'  找到 "{phrase}" at offset {idx}')
        print(f'    上下文: {printable}')
    else:
        print(f'  未找到 "{phrase}"')

# 2. 在 RK 版 .so 中搜索
print()
print('=== 在 RK 版 .so 中搜索 ===')
with zipfile.ZipFile('releases/x7p/bixia-qq-rk-0.1.0.amr', 'r') as z:
    rk_so = z.read('libs/libjsapi_bridge.so')

for phrase in phrases:
    for encoding in ['utf-8', 'gbk', 'gb2312']:
        try:
            encoded = phrase.encode(encoding)
            break
        except:
            continue
    idx = rk_so.find(encoded)
    if idx >= 0:
        start = max(0, idx - 60)
        end = min(len(rk_so), idx + 120)
        context = rk_so[start:end]
        printable = ''.join(chr(b) if 32 <= b < 127 else '.' for b in context)
        print(f'  找到 "{phrase}" at offset {idx}')
        print(f'    上下文: {printable}')

# 3. 搜索 LoliCVi CVI 版是否有同样的问题
print()
print('=== 对比：LoliCVi v1.12.117 JS 中的 NATIVE BRIDGE ===')
with zipfile.ZipFile('releases/cvi/loli_cvi_v1.12.117.amr', 'r') as z:
    for info in z.infolist():
        if info.filename.endswith('.js'):
            data = z.read(info.filename)
            if b'NATIVE BRIDGE' in data or b'native bridge' in data.lower():
                print(f'  {info.filename}: 包含 NATIVE BRIDGE')
