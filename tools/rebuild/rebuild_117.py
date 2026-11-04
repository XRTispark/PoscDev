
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

src_amr = 'releases/x7p/loli_v1.12.117.amr'
cvi_so_path = 'libs/installed_cvi_original.so'
out_amr = 'releases/cvi/loli_cvi_v1.12.117.amr'

with open(cvi_so_path, 'rb') as f:
    cvi_so = f.read()
cvi_size = len(cvi_so)
cvi_md5 = hashlib.md5(cvi_so).hexdigest()
print(f'CVI .so: size={cvi_size}, md5={cvi_md5}')

with zipfile.ZipFile(src_amr, 'r') as zin:
    manifest_raw = zin.read('manifest.json')
    manifest_text = manifest_raw.decode('utf-8-sig')
    manifest = json.loads(manifest_text)

so_key = 'libs/libjsapi_bridge.so'
if so_key in manifest['cert']:
    old_size = manifest['cert'][so_key]['size']
    old_md5 = manifest['cert'][so_key]['md5']
    print(f'原 .so: size={old_size}, md5={old_md5}')
    manifest['cert'][so_key]['size'] = cvi_size
    manifest['cert'][so_key]['md5'] = cvi_md5
    print(f'新 .so: size={cvi_size}, md5={cvi_md5}')

with zipfile.ZipFile(src_amr, 'r') as zin:
    with zipfile.ZipFile(out_amr, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename == 'libs/libjsapi_bridge.so':
                zout.writestr(item.filename, cvi_so)
                print(f'替换: {item.filename} ({item.file_size} -> {cvi_size})')
            elif item.filename == 'manifest.json':
                new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)
                zout.writestr(item.filename, new_manifest)
                print('更新: manifest.json')
            else:
                zout.writestr(item, zin.read(item.filename))

out_size = os.path.getsize(out_amr)
print(f'输出: {out_amr} ({out_size/1024/1024:.2f} MB)')

with zipfile.ZipFile(out_amr, 'r') as z:
    file_count = len(z.namelist())
    print(f'文件数: {file_count}')

    so_data = z.read('libs/libjsapi_bridge.so')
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

print()
print('=== 全部验证通过! ===')
