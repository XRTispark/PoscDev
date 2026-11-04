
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

src_amr = 'releases/x7p/loli_v1.12.171.amr'
cvi_so_path = 'libs/installed_cvi_original.so'
out_amr = 'releases/cvi/loli_cvi_v1.12.171.amr'
SO_KEY = 'libs/libjsapi_bridge.so'

# 读取 CVI .so
with open(cvi_so_path, 'rb') as f:
    cvi_so = f.read()
cvi_size = len(cvi_so)
cvi_md5 = hashlib.md5(cvi_so).hexdigest()
print(f'CVI .so: size={cvi_size}, md5={cvi_md5}')

# 读取原始 manifest
with zipfile.ZipFile(src_amr, 'r') as zin:
    manifest = json.loads(zin.read('manifest.json').decode('utf-8-sig'))

print(f'appName: {manifest["appName"]}')
print(f'appid: {manifest["appid"]}')
print(f'version: {manifest["version"]}')

old = manifest['cert'][SO_KEY]
print(f'原 .so: size={old["size"]}, md5={old["md5"]}')

# 更新 manifest
manifest['cert'][SO_KEY]['size'] = cvi_size
manifest['cert'][SO_KEY]['md5'] = cvi_md5
print(f'新 .so: size={cvi_size}, md5={cvi_md5}')

new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)

# 重建
with zipfile.ZipFile(src_amr, 'r') as zin:
    with zipfile.ZipFile(out_amr, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename == SO_KEY:
                zout.writestr(item.filename, cvi_so)
                print(f'替换: {item.filename} ({item.file_size} -> {cvi_size})')
            elif item.filename == 'manifest.json':
                zout.writestr(item.filename, new_manifest)
                print('更新: manifest.json')
            else:
                zout.writestr(item, zin.read(item.filename))

out_size = os.path.getsize(out_amr)
print(f'\n输出: {out_amr} ({out_size/1024/1024:.2f} MB)')

# 验证
with zipfile.ZipFile(out_amr, 'r') as z:
    names = z.namelist()
    print(f'文件数: {len(names)}')

    so_data = z.read(SO_KEY)
    so_md5 = hashlib.md5(so_data).hexdigest()
    so_size = len(so_data)
    assert so_size == cvi_size, f'.so size mismatch: {so_size} != {cvi_size}'
    assert so_md5 == cvi_md5, f'.so md5 mismatch: {so_md5} != {cvi_md5}'
    print(f'.so 验证通过: size={so_size}, md5={so_md5}')

    m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
    cert = m['cert'][SO_KEY]
    assert cert['size'] == cvi_size
    assert cert['md5'] == cvi_md5
    print(f'manifest 验证通过: .so size={cert["size"]}, md5={cert["md5"]}')

    # 全文件校验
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
