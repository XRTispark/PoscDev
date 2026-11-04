
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import zipfile, json

# 分析 v1.12.22 的所有 JS 模块
amr_1222 = r'C:\Users\Ispark\Downloads\1.12.22.amr'
amr_1141 = 'releases/x7p/loli_v1.14.1.amr'

print('=== v1.12.22 ===')
with zipfile.ZipFile(amr_1222, 'r') as z:
    names = z.namelist()
    manifest = json.loads(z.read('manifest.json').decode('utf-8-sig'))
    print(f'version: {manifest["version"]}')
    print(f'appid: {manifest["appid"]}')
    print(f'文件数: {len(names)}')
    print(f'\n--- 全部 JS 模块 ---')
    for name in sorted(names):
        if name.endswith('.js.bin') or (name.endswith('.js') and not name.endswith('.json')):
            info = z.getinfo(name)
            print(f'  {name}: {info.file_size} bytes')

print('\n\n=== v1.14.1 ===')
with zipfile.ZipFile(amr_1141, 'r') as z:
    names = z.namelist()
    manifest = json.loads(z.read('manifest.json').decode('utf-8-sig'))
    print(f'version: {manifest["version"]}')
    print(f'文件数: {len(names)}')
    print(f'\n--- 全部 JS 模块 ---')
    for name in sorted(names):
        if name.endswith('.js.bin') or (name.endswith('.js') and not name.endswith('.json')):
            info = z.getinfo(name)
            print(f'  {name}: {info.file_size} bytes')
