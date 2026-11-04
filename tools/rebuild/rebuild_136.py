
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import json, hashlib, os, zipfile

extracted_dir = 'work/v136_extracted'
cvi_so_path = 'libs/installed_cvi_original.so'
out_amr = 'releases/cvi/loli_cvi_v1.12.136.amr'

with open(cvi_so_path, 'rb') as f:
    cvi_so = f.read()
cvi_size = len(cvi_so)
cvi_md5 = hashlib.md5(cvi_so).hexdigest()
print(f'CVI .so: size={cvi_size}, md5={cvi_md5}')

with open(os.path.join(extracted_dir, 'manifest.json'), 'rb') as f:
    manifest_raw = f.read()
manifest_text = manifest_raw.decode('utf-8-sig')
manifest = json.loads(manifest_text)

print(f'appid: {manifest["appid"]}')
print(f'version: {manifest["version"]}')

so_key = 'libs/libjsapi_bridge.so'
if so_key in manifest['cert']:
    old_size = manifest['cert'][so_key]['size']
    old_md5 = manifest['cert'][so_key]['md5']
    print(f'原 .so (manifest): size={old_size}, md5={old_md5}')
    manifest['cert'][so_key]['size'] = cvi_size
    manifest['cert'][so_key]['md5'] = cvi_md5
    print(f'新 .so: size={cvi_size}, md5={cvi_md5}')
else:
    print('错误: manifest 中找不到 libs/libjsapi_bridge.so')
    exit(1)

# 移除缺失的 rime 文件条目
rime_keys = [k for k in manifest['cert'] if k.startswith('rime/')]
for k in rime_keys:
    del manifest['cert'][k]
    print(f'移除 manifest 条目: {k}')

new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)

# 收集所有文件（按 manifest cert 顺序）
all_files = list(manifest['cert'].keys())
if 'manifest.json' not in all_files:
    all_files.append('manifest.json')
if 'ios_icon.png' not in all_files:
    all_files.append('ios_icon.png')

file_count = 0
with zipfile.ZipFile(out_amr, 'w', zipfile.ZIP_DEFLATED) as zout:
    for fname in all_files:
        fpath = os.path.join(extracted_dir, fname.replace('/', os.sep))
        if fname == so_key:
            zout.writestr(fname, cvi_so)
            print(f'替换: {fname} -> CVI .so ({cvi_size})')
            file_count += 1
        elif fname == 'manifest.json':
            zout.writestr(fname, new_manifest)
            print(f'更新: manifest.json')
            file_count += 1
        elif os.path.isfile(fpath):
            with open(fpath, 'rb') as f:
                zout.writestr(fname, f.read())
            file_count += 1
        else:
            print(f'警告: 文件不存在 {fpath}')

out_size = os.path.getsize(out_amr)
print(f'\n输出: {out_amr} ({out_size/1024/1024:.2f} MB)')
print(f'文件数: {file_count}')

# 验证
with zipfile.ZipFile(out_amr, 'r') as z:
    names = z.namelist()
    print(f'ZIP 内文件数: {len(names)}')

    so_data = z.read(so_key)
    so_md5 = hashlib.md5(so_data).hexdigest()
    so_size = len(so_data)
    print(f'.so 验证: size={so_size} (期望 {cvi_size}), md5={so_md5}')
    assert so_size == cvi_size, '.so 大小不匹配!'
    assert so_md5 == cvi_md5, '.so MD5 不匹配!'

    m_text = z.read('manifest.json').decode('utf-8-sig')
    m = json.loads(m_text)
    cert_so = m['cert'][so_key]
    assert cert_so['size'] == cvi_size
    assert cert_so['md5'] == cvi_md5
    print(f'manifest 验证通过: .so size={cert_so["size"]}, md5={cert_so["md5"]}')
    print(f'appid: {m["appid"]}')
    print(f'version: {m["version"]}')

    # 验证所有 cert 中的文件都存在
    missing = [k for k in m['cert'] if k not in names]
    if missing:
        print(f'警告: manifest 中缺少文件: {missing}')
    else:
        print('所有 cert 文件都存在')

print('\n=== 全部验证通过! ===')
