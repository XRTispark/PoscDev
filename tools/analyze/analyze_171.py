
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import zipfile, json, hashlib, os

amr_path = 'releases/x7p/loli_v1.12.171.amr'
file_size = os.path.getsize(amr_path)
print(f'文件大小: {file_size} bytes ({file_size/1024/1024:.2f} MB)')

try:
    with zipfile.ZipFile(amr_path, 'r') as z:
        names = z.namelist()
        print(f'文件数: {len(names)}')

        # manifest
        manifest_raw = z.read('manifest.json')
        has_bom = manifest_raw[:3] == bytes([0xEF, 0xBB, 0xBF])
        manifest = json.loads(manifest_raw.decode('utf-8-sig'))
        print(f'manifest BOM: {has_bom}')
        print(f'appName: {manifest.get("appName")}')
        print(f'appid: {manifest.get("appid")}')
        print(f'version: {manifest.get("version")}')
        print(f'cert 文件数: {len(manifest.get("cert", {}))}')

        # .so 文件
        print(f'\n=== .so 文件 ===')
        for f in z.infolist():
            if f.filename.endswith('.so'):
                data = z.read(f.filename)
                md5 = hashlib.md5(data).hexdigest()
                ei_class = data[4] if data[:4] == b'\x7fELF' else None
                print(f'  {f.filename}')
                print(f'    size: {f.file_size} ({f.file_size/1024/1024:.2f} MB)')
                print(f'    md5:  {md5}')
                print(f'    ELF:  {"32-bit" if ei_class==1 else "64-bit" if ei_class==2 else "N/A"}')
                # manifest cert
                if f.filename in manifest.get('cert', {}):
                    cert = manifest['cert'][f.filename]
                    print(f'    cert size: {cert["size"]}')
                    print(f'    cert md5:  {cert["md5"]}')

        # 文件完整性检查
        print(f'\n=== 文件完整性 ===')
        all_ok = True
        for fname, cert in manifest['cert'].items():
            try:
                data = z.read(fname)
                if len(data) != cert['size'] or hashlib.md5(data).hexdigest() != cert['md5']:
                    print(f'  不一致: {fname}')
                    all_ok = False
            except KeyError:
                print(f'  缺失: {fname}')
                all_ok = False
        if all_ok:
            print(f'  全部 {len(manifest["cert"])} 个文件校验通过')

except zipfile.BadZipFile as e:
    print(f'ZIP 损坏: {e}')
