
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

# 从 bixia-qq 的 JS 字节码中提取可读字符串
amr_path = 'releases/x7p/bixia-qq-rk-0.1.0.amr'

with zipfile.ZipFile(amr_path, 'r') as z:
    # 重点检查 device-runtime, index.js, cloud-api
    target_files = [
        'device-runtime-b12116de.js.bin',
        'index.js.bin',
        'cloud-api-69f4412e.js.bin',
        'apps_qqbot.js.bin',
        'service.js.bin',
    ]

    for fname in target_files:
        print(f'\n=== {fname} ===')
        data = z.read(fname)

        # 提取 UTF-8 中文字符串（连续的可打印 ASCII + 中文字符）
        # 先找包含 "NATIVE BRIDGE" 或 "身份" 的区域
        targets = [b'NATIVE BRIDGE', b'native bridge', b'NATIVE', b'BRIDGE',
                   '设备身份'.encode('utf-8'),
                   '身份模块'.encode('utf-8'),
                   '未绑定'.encode('utf-8'),
                   '绑定'.encode('utf-8'),
                   'identity'.encode('utf-8'),
                   'deviceId'.encode('utf-8'),
                   ]

        for target in targets:
            idx = 0
            while True:
                idx = data.find(target, idx)
                if idx < 0:
                    break
                # 提取前后各 200 字节
                start = max(0, idx - 100)
                end = min(len(data), idx + 200)
                context = data[start:end]
                # 尝试 UTF-8 解码，不可解码的用 . 代替
                try:
                    text = context.decode('utf-8', errors='replace')
                except:
                    text = ''.join(chr(b) if 32 <= b < 127 else '.' for b in context)
                print(f'  找到 "{target.decode("utf-8", errors="replace")}" at offset {idx}:')
                print(f'    {text[:300]}')
                idx += len(target)
