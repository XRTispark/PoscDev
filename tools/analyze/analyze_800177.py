
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import zipfile, json, hashlib, os, re

amr_path = 'releases/cvi/8001779591038449.amr'

print(f'文件大小: {os.path.getsize(amr_path)} bytes ({os.path.getsize(amr_path)/1024/1024:.2f} MB)')
print()

try:
    with zipfile.ZipFile(amr_path, 'r') as z:
        names = z.namelist()
        print(f'=== 文件列表 ({len(names)} 个) ===')
        for info in z.infolist():
            print(f'  {info.filename:70s} {info.file_size:>10d}')

        print()

        # 读取 manifest
        manifest_raw = z.read('manifest.json')
        has_bom = manifest_raw[:3] == bytes([0xEF, 0xBB, 0xBF])
        manifest = json.loads(manifest_raw.decode('utf-8-sig'))

        print('=== manifest.json ===')
        print(json.dumps(manifest, indent=2, ensure_ascii=False)[:3000])
        print()
        print(f'manifest BOM: {has_bom}')

        # 查找 .so 文件
        print()
        print('=== .so 文件 ===')
        so_key = None
        for f in z.infolist():
            if f.filename.endswith('.so'):
                data = z.read(f.filename)
                md5 = hashlib.md5(data).hexdigest()
                print(f'  文件名: {f.filename}')
                print(f'  大小:   {f.file_size} ({f.file_size/1024/1024:.2f} MB)')
                print(f'  MD5:    {md5}')
                if data[:4] == b'\x7fELF':
                    ei_class = data[4]
                    print(f'  ELF:    {"32-bit" if ei_class==1 else "64-bit"} {"LE" if data[5]==1 else "BE"}')
                so_key = f.filename

        # manifest cert 中的 .so 条目
        print()
        print('=== manifest cert 中的 .so 条目 ===')
        if 'cert' in manifest:
            for key, val in manifest['cert'].items():
                if key.endswith('.so'):
                    print(f'  {key}')
                    print(f'    size: {val["size"]}')
                    print(f'    md5:  {val["md5"]}')

        # 顶层字段
        print()
        print('=== manifest 顶层字段 ===')
        for key in manifest:
            if key == 'cert':
                print(f'  {key}: {len(manifest[key])} 个文件')
            elif isinstance(manifest[key], (dict, list)):
                print(f'  {key}: {json.dumps(manifest[key], ensure_ascii=False)[:200]}')
            else:
                print(f'  {key}: {manifest[key]}')

        # DeviceIdentity 检查
        print()
        print('=== DeviceIdentity 相关检查 ===')
        for info in z.infolist():
            if info.filename.endswith('.js.bin') or info.filename.endswith('.js'):
                data = z.read(info.filename)
                for kw in [b'DeviceIdentity', b'deviceIdentity', b'NATIVE BRIDGE', b'native bridge', b'cloudbrowser', b'CloudBrowser']:
                    if kw in data:
                        print(f'  {info.filename}: 包含 {kw.decode()}')

except zipfile.BadZipFile as e:
    print(f'ZIP 损坏: {e}')
