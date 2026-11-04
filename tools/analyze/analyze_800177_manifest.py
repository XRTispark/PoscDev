
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import json, os, hashlib

extract_dir = 'work/_extract_800177'

# 读取 manifest
manifest_path = os.path.join(extract_dir, 'manifest.json')
with open(manifest_path, 'rb') as f:
    raw = f.read()
has_bom = raw[:3] == bytes([0xEF, 0xBB, 0xBF])
manifest = json.loads(raw.decode('utf-8-sig'))

print(f'manifest BOM: {has_bom}')
print(f'manifest 大小: {len(raw)} bytes')

# 顶层字段
print('\n=== manifest 顶层字段 ===')
for key in manifest:
    if key == 'cert':
        print(f'  {key}: {len(manifest[key])} 个文件')
    elif isinstance(manifest[key], (dict, list)):
        print(f'  {key}: {json.dumps(manifest[key], ensure_ascii=False)[:200]}')
    else:
        print(f'  {key}: {manifest[key]}')

# 检查 .so 文件
print('\n=== .so 文件 ===')
for relpath in ['libs/arm64-orange/libjsapi_browser.so', 'libs/libjsapi_browser_12345.so']:
    fpath = os.path.join(extract_dir, relpath.replace('/', os.sep))
    if os.path.isfile(fpath):
        with open(fpath, 'rb') as f:
            data = f.read()
        md5 = hashlib.md5(data).hexdigest()
        ei_class = data[4] if data[:4] == b'\x7fELF' else None
        print(f'  {relpath}')
        print(f'    大小: {len(data)} ({len(data)/1024/1024:.2f} MB)')
        print(f'    MD5:  {md5}')
        print(f'    ELF:  {"32-bit" if ei_class==1 else "64-bit" if ei_class==2 else "N/A"}')

# 检查 manifest cert 中的 .so 条目
print('\n=== manifest cert 中的 .so 条目 ===')
for key, val in manifest['cert'].items():
    if key.endswith('.so'):
        print(f'  {key}')
        print(f'    size: {val["size"]}')
        print(f'    md5:  {val["md5"]}')
        # 检查文件是否完整
        fpath = os.path.join(extract_dir, key.replace('/', os.sep))
        if os.path.isfile(fpath):
            actual_size = os.path.getsize(fpath)
            if actual_size != val['size']:
                print(f'    实际大小: {actual_size} (不匹配! 差 {val["size"] - actual_size})')
            else:
                print(f'    实际大小: {actual_size} (匹配)')

# 检查 libWPEWebKit
print('\n=== libWPEWebKit 文件 ===')
for key, val in manifest['cert'].items():
    if 'WPEWebKit' in key or 'wpe' in key.lower():
        fpath = os.path.join(extract_dir, key.replace('/', os.sep))
        actual_size = os.path.getsize(fpath) if os.path.isfile(fpath) else 0
        print(f'  {key}')
        print(f'    期望大小: {val["size"]} ({val["size"]/1024/1024:.2f} MB)')
        print(f'    实际大小: {actual_size} ({actual_size/1024/1024:.2f} MB)')
        if actual_size != val['size']:
            print(f'    截断! 缺少 {val["size"] - actual_size} bytes')

# 检查所有不完整的文件
print('\n=== 不完整文件列表 ===')
incomplete = []
for key, val in manifest['cert'].items():
    fpath = os.path.join(extract_dir, key.replace('/', os.sep))
    if not os.path.isfile(fpath):
        print(f'  缺失: {key}')
        incomplete.append(key)
    elif os.path.getsize(fpath) != val['size']:
        actual = os.path.getsize(fpath)
        print(f'  截断: {key} (实际 {actual} / 期望 {val["size"]})')
        incomplete.append(key)

if not incomplete:
    print('  所有文件完整')

# DeviceIdentity 检查
print('\n=== DeviceIdentity 检查 ===')
for fname in ['app.js', 'index.js', 'frame.js']:
    fpath = os.path.join(extract_dir, fname)
    if os.path.isfile(fpath):
        with open(fpath, 'rb') as f:
            data = f.read()
        for kw in [b'DeviceIdentity', b'deviceIdentity', b'NATIVE BRIDGE']:
            if kw in data:
                print(f'  {fname}: 包含 {kw.decode()}')
