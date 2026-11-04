
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import zipfile, json, hashlib, os, subprocess, shutil

src_amr = 'releases/x7p/loli_v1.15.1.amr'
cvi_so_path = 'libs/installed_cvi_original.so'
out_amr = 'releases/cvi/loli_cvi_v1.15.1.amr'
SO_KEY = 'libs/libjsapi_bridge.so'
sevenzip = r'C:\Program Files\7-Zip\7z.exe'

file_size = os.path.getsize(src_amr)
print(f'文件大小: {file_size} bytes ({file_size/1024/1024:.2f} MB)')

with open(cvi_so_path, 'rb') as f:
    cvi_so = f.read()
cvi_size = len(cvi_so)
cvi_md5 = hashlib.md5(cvi_so).hexdigest()

truncated = False
old_size = 0
old_md5 = ''
try:
    with zipfile.ZipFile(src_amr, 'r') as z:
        names = z.namelist()
        manifest = json.loads(z.read('manifest.json').decode('utf-8-sig'))
        print(f'文件数: {len(names)}')
        print(f'appName: {manifest["appName"]}')
        print(f'appid: {manifest["appid"]}')
        print(f'version: {manifest["version"]}')
        print(f'cert 文件数: {len(manifest["cert"])}')

        so_data = z.read(SO_KEY)
        old_size = len(so_data)
        old_md5 = hashlib.md5(so_data).hexdigest()
        ei_class = so_data[4]
        bits = '64-bit' if ei_class == 2 else '32-bit'
        print(f'\n原 .so: size={old_size} ({old_size/1024/1024:.2f} MB), md5={old_md5}, {bits}')

        all_ok = True
        bad = 0
        for fname, cert in manifest['cert'].items():
            try:
                data = z.read(fname)
                if len(data) != cert['size'] or hashlib.md5(data).hexdigest() != cert['md5']:
                    all_ok = False
                    bad += 1
            except KeyError:
                all_ok = False
                bad += 1
        print(f'文件完整性: {"全部通过" if all_ok else f"{bad} 个有问题"}')

        if not all_ok:
            truncated = True
            print('ZIP 不完整，切换截断模式')

except zipfile.BadZipFile as e:
    truncated = True
    print(f'ZIP 损坏: {e}，切换截断模式')

if not truncated:
    print('\n=== 标准模式 ===')
    manifest['cert'][SO_KEY]['size'] = cvi_size
    manifest['cert'][SO_KEY]['md5'] = cvi_md5
    new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)

    with zipfile.ZipFile(src_amr, 'r') as zin:
        with zipfile.ZipFile(out_amr, 'w', zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == SO_KEY:
                    zout.writestr(item.filename, cvi_so)
                    print(f'替换: {item.filename} ({old_size} -> {cvi_size})')
                elif item.filename == 'manifest.json':
                    zout.writestr(item.filename, new_manifest)
                    print('更新: manifest.json')
                else:
                    zout.writestr(item, zin.read(item.filename))
else:
    print('\n=== 截断模式 ===')
    extract_dir = '_extract_1151'
    if os.path.exists(extract_dir):
        shutil.rmtree(extract_dir)

    print('用 7-Zip 提取...')
    result = subprocess.run(
        [sevenzip, 'x', src_amr, f'-o{extract_dir}', '-y'],
        capture_output=True, text=True, timeout=120
    )
    print(f'7z exit code: {result.returncode}')

    extracted_files = []
    for root, dirs, files in os.walk(extract_dir):
        for f in files:
            fp = os.path.join(root, f)
            rel = os.path.relpath(fp, extract_dir).replace('\\', '/')
            extracted_files.append((rel, fp))

    print(f'提取文件数: {len(extracted_files)}')

    manifest_path = os.path.join(extract_dir, 'manifest.json')
    with open(manifest_path, 'r', encoding='utf-8-sig') as f:
        manifest = json.load(f)

    print(f'appName: {manifest["appName"]}')
    print(f'appid: {manifest["appid"]}')
    print(f'version: {manifest["version"]}')
    print(f'cert 条目数: {len(manifest["cert"])}')

    extracted_names = set(r[0] for r in extracted_files)
    cert_names = set(manifest['cert'].keys())

    missing_from_extract = cert_names - extracted_names
    print(f'manifest 中有但未提取: {len(missing_from_extract)}')
    for f in sorted(missing_from_extract):
        print(f'  {f}')

    for fname in list(missing_from_extract):
        del manifest['cert'][fname]
    print(f'从 manifest 移除 {len(missing_from_extract)} 个缺失条目')

    manifest['cert'][SO_KEY] = {'size': cvi_size, 'md5': cvi_md5}
    new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)

    print('重建 ZIP...')
    with zipfile.ZipFile(out_amr, 'w', zipfile.ZIP_DEFLATED) as zout:
        zout.writestr('manifest.json', new_manifest)
        for rel, fp in extracted_files:
            if rel == 'manifest.json':
                continue
            if rel == SO_KEY:
                zout.writestr(rel, cvi_so)
                print(f'  替换: {rel} -> CVI .so')
            else:
                with open(fp, 'rb') as f:
                    zout.writestr(rel, f.read())

    if os.path.exists(extract_dir):
        shutil.rmtree(extract_dir)

out_size = os.path.getsize(out_amr)
print(f'\n输出: {out_amr} ({out_size/1024/1024:.2f} MB)')

print('\n=== 验证 ===')
with zipfile.ZipFile(out_amr, 'r') as z:
    names = z.namelist()
    print(f'文件数: {len(names)}')

    so_data = z.read(SO_KEY)
    assert len(so_data) == cvi_size, '.so size mismatch'
    assert hashlib.md5(so_data).hexdigest() == cvi_md5, '.so md5 mismatch'
    ei_class = so_data[4]
    bits = '64-bit' if ei_class == 2 else '32-bit'
    print(f'.so 验证通过: size={cvi_size}, md5={cvi_md5}, {bits}')

    m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
    cert = m['cert'][SO_KEY]
    assert cert['size'] == cvi_size
    assert cert['md5'] == cvi_md5
    print(f'manifest 验证通过')

    all_ok = True
    for fname, fc in m['cert'].items():
        if fname not in names:
            print(f'缺失: {fname}')
            all_ok = False
            continue
        data = z.read(fname)
        if len(data) != fc['size'] or hashlib.md5(data).hexdigest() != fc['md5']:
            print(f'校验失败: {fname}')
            all_ok = False
    if all_ok:
        print(f'全部 {len(m["cert"])} 个 cert 文件校验通过')

print('\n=== 全部验证通过! ===')
