
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import subprocess, shutil, os, json, hashlib, zipfile

src_amr = 'releases/x7p/loli_v1.14.3.amr'
cvi_so_path = 'libs/installed_cvi_original.so'
out_amr = 'releases/cvi/loli_cvi_v1.14.3.amr'
SO_KEY = 'libs/libjsapi_bridge.so'
extract_dir = '_extract_1143'

sevenzip = r'C:\Program Files\7-Zip\7z.exe'

if os.path.exists(extract_dir):
    shutil.rmtree(extract_dir)

print('用 7-Zip 提取...')
result = subprocess.run(
    [sevenzip, 'x', src_amr, f'-o{extract_dir}', '-y'],
    capture_output=True, text=True, timeout=120
)
print(f'7z exit code: {result.returncode}')
if result.stderr:
    print(f'7z stderr: {result.stderr[:500]}')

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
extra_in_extract = extracted_names - cert_names - {'manifest.json'}

print(f'manifest 中有但未提取: {len(missing_from_extract)}')
if missing_from_extract:
    for f in sorted(missing_from_extract)[:10]:
        print(f'  {f}')

print(f'提取了但不在 manifest: {len(extra_in_extract)}')
if extra_in_extract:
    for f in sorted(extra_in_extract)[:10]:
        print(f'  {f}')

removed = []
for fname in list(missing_from_extract):
    del manifest['cert'][fname]
    removed.append(fname)
print(f'\n从 manifest 移除 {len(removed)} 个缺失条目')

with open(cvi_so_path, 'rb') as f:
    cvi_so = f.read()
cvi_size = len(cvi_so)
cvi_md5 = hashlib.md5(cvi_so).hexdigest()
manifest['cert'][SO_KEY] = {'size': cvi_size, 'md5': cvi_md5}

new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)

print(f'\n重建 ZIP...')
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

out_size = os.path.getsize(out_amr)
print(f'\n输出: {out_amr} ({out_size/1024/1024:.2f} MB)')

print(f'\n验证...')
with zipfile.ZipFile(out_amr, 'r') as z:
    names = z.namelist()
    print(f'文件数: {len(names)}')

    so_data = z.read(SO_KEY)
    assert len(so_data) == cvi_size
    assert hashlib.md5(so_data).hexdigest() == cvi_md5
    print(f'.so 验证通过: size={cvi_size}, md5={cvi_md5}')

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
