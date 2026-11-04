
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

amr_path = 'releases/cvi/yllq.amr'

with zipfile.ZipFile(amr_path, 'r') as z:
    # 1. 检查 RK .so 中的模块
    print('=== RK .so (libjsapi_cloudbrowser.so) 模块分析 ===')
    so_data = z.read('libs/libjsapi_cloudbrowser.so')

    # 提取符号
    symbols = []
    current = []
    for b in so_data:
        if (65 <= b <= 90) or (97 <= b <= 122) or (48 <= b <= 57) or b == 95:
            current.append(chr(b))
        else:
            if len(current) >= 8:
                s = ''.join(current)
                if s[0].isalpha() or s[0] == '_':
                    symbols.append(s)
            current = []

    # Bridge 类
    print('\n--- Bridge/CreateClass 模块 ---')
    bridge_classes = set()
    for s in symbols:
        if 'Bridge' in s and 'CreateClass' in s:
            # 提取类名
            m = re.search(r'(\d+)([A-Z][a-zA-Z]+Bridge)', s)
            if m:
                bridge_classes.add(m.group(2))
            # 也匹配 createDeviceIdentity 等工厂函数
        if 'createDevice' in s or 'DeviceIdentity' in s:
            bridge_classes.add(s[:80])

    for bc in sorted(bridge_classes):
        print(f'  {bc}')

    # DeviceIdentity 相关
    print('\n--- DeviceIdentity 相关符号 ---')
    di_syms = [s for s in set(symbols) if 'DeviceIdentity' in s or 'deviceIdentity' in s or 'createDeviceIdentity' in s]
    for s in sorted(di_syms)[:30]:
        print(f'  {s}')

    # 所有 CreateClass 函数
    print('\n--- 所有 CreateClass 函数 ---')
    cc_syms = [s for s in set(symbols) if 'CreateClass' in s and 'JQModuleEnv' in s]
    for s in sorted(cc_syms)[:30]:
        # 提取类名
        m = re.search(r'(\d+)([A-Z][a-zA-Z]+)11CreateClass', s)
        if m:
            print(f'  {m.group(2)}')
        else:
            print(f'  {s[:80]}')

    # 搜索 cloudbrowser 特有模块
    print('\n--- cloudbrowser/browser 相关字符串 ---')
    cb_strings = [s for s in set(symbols) if 'cloud' in s.lower() or 'browser' in s.lower() or 'Browser' in s]
    for s in sorted(cb_strings)[:30]:
        print(f'  {s[:100]}')

    # 2. 检查 JS 中的 DeviceIdentity 使用
    print('\n\n=== JS 中 DeviceIdentity 使用分析 ===')
    for fname in ['app.js.bin', 'index.js.bin']:
        data = z.read(fname)
        idx = data.find(b'DeviceIdentity')
        while idx >= 0:
            start = max(0, idx - 80)
            end = min(len(data), idx + 120)
            context = data[start:end].decode('utf-8', errors='replace')
            print(f'\n  [{fname}] at offset {idx}:')
            print(f'    {context[:250]}')
            idx = data.find(b'DeviceIdentity', idx + 14)

    # 3. 检查 CVI bridge .so 是否有 cloudbrowser 模块
    print('\n\n=== CVI bridge .so 对比 ===')
    with open('libs/installed_cvi_original.so', 'rb') as f:
        cvi_data = f.read()

    cvi_symbols = []
    current = []
    for b in cvi_data:
        if (65 <= b <= 90) or (97 <= b <= 122) or (48 <= b <= 57) or b == 95:
            current.append(chr(b))
        else:
            if len(current) >= 8:
                s = ''.join(current)
                if s[0].isalpha() or s[0] == '_':
                    cvi_symbols.append(s)
            current = []

    cvi_cb = [s for s in set(cvi_symbols) if 'cloud' in s.lower() or 'browser' in s.lower() or 'Browser' in s]
    print(f'CVI bridge .so 中 cloudbrowser 相关符号: {len(cvi_cb)} 个')
    for s in sorted(cvi_cb)[:20]:
        print(f'  {s[:100]}')

    # 检查 CVI .so 中是否有 cloudbrowser.so 相关路径
    for phrase in [b'cloudbrowser', b'cloud_browser', b'CloudBrowser']:
        idx = cvi_data.find(phrase)
        if idx >= 0:
            print(f'  CVI .so 中找到 {phrase.decode()} at offset {idx}')

    # 4. 检查设备上是否有 cloudbrowser .so
    print('\n\n=== .so 名称对比 ===')
    print(f'  本包:     libjsapi_cloudbrowser.so (14.07 MB, 64-bit)')
    print(f'  LoliCVi:  libjsapi_bridge.so (9.04 MB, 32-bit CVI)')
    print(f'  这是两个不同的原生库，不能互相替换')
