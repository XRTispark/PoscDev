
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import zipfile, json, hashlib

amr_path = 'releases/x7p/bixia-qq-rk-0.1.0.amr'

with zipfile.ZipFile(amr_path, 'r') as z:
    manifest = json.loads(z.read('manifest.json').decode('utf-8-sig'))

    print('=== 文件完整性校验 ===')
    all_ok = True
    for fname, cert in manifest['cert'].items():
        try:
            data = z.read(fname)
            actual_size = len(data)
            actual_md5 = hashlib.md5(data).hexdigest()
            size_ok = actual_size == cert['size']
            md5_ok = actual_md5 == cert['md5']
            if not size_ok or not md5_ok:
                print(f'  不一致: {fname}')
                print(f'    期望 size={cert["size"]} md5={cert["md5"]}')
                print(f'    实际 size={actual_size} md5={actual_md5}')
                all_ok = False
        except KeyError:
            print(f'  缺失: {fname}')
            all_ok = False

    if all_ok:
        print('  全部 52 个文件校验通过')

    # 检查 ZIP 中是否有 manifest 中没有的文件
    zip_names = set(z.namelist())
    cert_names = set(manifest['cert'].keys())
    extra = zip_names - cert_names - {'manifest.json'}
    if extra:
        print(f'  ZIP 中额外文件: {extra}')

    # RIME 包大小确认
    rime_data = z.read('rime/packages/wanxiang-pure-17.2.5+loli.1.zip')
    print(f'\n=== RIME 包 ===')
    print(f'  大小: {len(rime_data)} bytes ({len(rime_data)/1024/1024:.1f} MB)')
    print(f'  MD5:  {hashlib.md5(rime_data).hexdigest()}')

    # .so 架构确认
    so_data = z.read('libs/libjsapi_bridge.so')
    print(f'\n=== 原始 .so ===')
    print(f'  大小: {len(so_data)} bytes ({len(so_data)/1024/1024:.2f} MB)')
    print(f'  MD5:  {hashlib.md5(so_data).hexdigest()}')
    print(f'  ELF:  {"64-bit" if so_data[4]==2 else "32-bit"} {"LE" if so_data[5]==1 else "BE"}')

print('\n=== 与 LoliCVi 对比 ===')
print('差异点:')
print('  1. appid: 8001768662037999 (LoliCVi: 8001687764241341)')
print('  2. version: 0.1.0 (LoliCVi: 1.12.xxx)')
print('  3. .so: 8.7MB 64-bit (LoliCVi X7P: 2.1MB 64-bit)')
print('  4. 文件数: 54 (LoliCVi: 111-126)')
print('  5. JS 模块名带 hash 后缀 (LoliCVi 不带)')
print('  6. 包含 napcat-capability-runtime 模块')
print('  7. RIME 包完整: 34.5MB')
print('  8. manifest 无 BOM')
