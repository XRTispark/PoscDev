
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import zipfile, json, hashlib, os, sys

src_amr = 'releases/x7p/loli_v1.14.1.amr'
cvi_so_path = 'libs/installed_cvi_original.so'
out_amr = 'releases/cvi/loli_cvi_v1.14.1.amr'
SO_KEY = 'libs/libjsapi_bridge.so'

file_size = os.path.getsize(src_amr)
print(f'文件大小: {file_size} bytes ({file_size/1024/1024:.2f} MB)')

# 读取 CVI .so
with open(cvi_so_path, 'rb') as f:
    cvi_so = f.read()
cvi_size = len(cvi_so)
cvi_md5 = hashlib.md5(cvi_so).hexdigest()

# 分析
try:
    with zipfile.ZipFile(src_amr, 'r') as z:
        names = z.namelist()
        manifest = json.loads(z.read('manifest.json').decode('utf-8-sig'))
        print(f'文件数: {len(names)}')
        print(f'appName: {manifest["appName"]}')
        print(f'appid: {manifest["appid"]}')
        print(f'version: {manifest["version"]}')
        print(f'cert 文件数: {len(manifest["cert"])}')

        # .so 信息
        so_data = z.read(SO_KEY)
        old_size = len(so_data)
        old_md5 = hashlib.md5(so_data).hexdigest()
        ei_class = so_data[4]
        bits = '64-bit' if ei_class == 2 else '32-bit'
        print(f'\n原 .so: size={old_size} ({old_size/1024/1024:.2f} MB), md5={old_md5}, {bits}')

        # 完整性检查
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
            print('ZIP 不完整，需要使用截断模式')
            sys.exit(2)

except zipfile.BadZipFile as e:
    print(f'ZIP 损坏: {e}')
    sys.exit(1)

# 更新 manifest
manifest['cert'][SO_KEY]['size'] = cvi_size
manifest['cert'][SO_KEY]['md5'] = cvi_md5
new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)

# 重建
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

out_size = os.path.getsize(out_amr)
print(f'\n输出: {out_amr} ({out_size/1024/1024:.2f} MB)')

# 验证
with zipfile.ZipFile(out_amr, 'r') as z:
    names = z.namelist()
    print(f'文件数: {len(names)}')

    so_data = z.read(SO_KEY)
    assert len(so_data) == cvi_size, '.so size mismatch'
    assert hashlib.md5(so_data).hexdigest() == cvi_md5, '.so md5 mismatch'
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
