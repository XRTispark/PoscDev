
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

# 在 CVI .so 中搜索所有可能的设备/身份相关类名和函数名
with open('libs/installed_cvi_original.so', 'rb') as f:
    data = f.read()

# 提取所有 C++ 符号（mangled names）
symbols = []
current = []
for b in data:
    if (65 <= b <= 90) or (97 <= b <= 122) or (48 <= b <= 57) or b == 95:  # A-Z, a-z, 0-9, _
        current.append(chr(b))
    else:
        if len(current) >= 10:
            s = ''.join(current)
            # 过滤掉纯数字开头的
            if s[0].isalpha() or s[0] == '_':
                symbols.append(s)
        current = []
if len(current) >= 10:
    symbols.append(''.join(current))

# 搜索设备相关的类
device_classes = [s for s in set(symbols) if re.search(r'[Dd]evice|Identity|Serial|Credential', s)]
print('=== CVI .so 中设备/身份相关符号 ===')
for s in sorted(device_classes)[:50]:
    print(f'  {s}')

# 搜索所有 Bridge 类
print('\n=== 所有 Bridge 类 ===')
bridge_classes = [s for s in set(symbols) if 'Bridge' in s and 'CreateClass' in s]
for s in sorted(bridge_classes):
    print(f'  {s}')

# 搜索 JSDevice 或 DeviceIdentity 相关
print('\n=== JS Device 相关 ===')
js_device = [s for s in set(symbols) if 'JSDevice' in s or 'DeviceIdentity' in s or 'DeviceJs' in s]
for s in sorted(js_device):
    print(f'  {s}')

# 搜索所有 JQModuleEnv 相关的创建函数
print('\n=== createXxx / CreateXxx 函数 ===')
create_funcs = [s for s in set(symbols) if ('create' in s.lower() or 'Create' in s) and ('PN11jqutil' in s or 'JQModule' in s)]
for s in sorted(create_funcs):
    print(f'  {s}')

# 对比 RK 版
print('\n\n=== RK .so 中设备/身份相关符号 ===')
import zipfile
with zipfile.ZipFile('releases/x7p/bixia-qq-rk-0.1.0.amr', 'r') as z:
    rk_data = z.read('libs/libjsapi_bridge.so')

rk_symbols = []
current = []
for b in rk_data:
    if (65 <= b <= 90) or (97 <= b <= 122) or (48 <= b <= 57) or b == 95:
        current.append(chr(b))
    else:
        if len(current) >= 10:
            s = ''.join(current)
            if s[0].isalpha() or s[0] == '_':
                rk_symbols.append(s)
        current = []
if len(current) >= 10:
    rk_symbols.append(''.join(current))

rk_device = [s for s in set(rk_symbols) if re.search(r'[Dd]evice|Identity|Serial|Credential', s)]
for s in sorted(rk_device)[:50]:
    print(f'  {s}')

print('\n=== RK 版 Bridge 类 ===')
rk_bridge = [s for s in set(rk_symbols) if 'Bridge' in s and 'CreateClass' in s]
for s in sorted(rk_bridge):
    print(f'  {s}')
