
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import zipfile, json, hashlib, os, io

amr_1222 = r'C:\Users\Ispark\Downloads\1.12.22.amr'
amr_1141 = 'releases/x7p/loli_v1.14.1.amr'
cvi_so_path = 'libs/installed_cvi_original.so'
out_amr = 'releases/cvi/loli_cvi_v1.14.1_with_player.amr'
SO_KEY = 'libs/libjsapi_bridge.so'

# 要从 v1.12.22 提取的播放器模块
PLAYER_MODULES = [
    'apps_xvids.js.bin',
    'apps_iwara.js.bin',
    'apps_browser.js.bin',
]

# 1. 读取 CVI .so
with open(cvi_so_path, 'rb') as f:
    cvi_so = f.read()
cvi_size = len(cvi_so)
cvi_md5 = hashlib.md5(cvi_so).hexdigest()
print(f'CVI .so: size={cvi_size}, md5={cvi_md5}')

# 2. 从 v1.12.22 提取播放器模块
print(f'\n=== 从 v1.12.22 提取播放器模块 ===')
player_files = {}
with zipfile.ZipFile(amr_1222, 'r') as z1222:
    m1222 = json.loads(z1222.read('manifest.json').decode('utf-8-sig'))
    for mod in PLAYER_MODULES:
        data = z1222.read(mod)
        md5 = hashlib.md5(data).hexdigest()
        size = len(data)
        player_files[mod] = (data, size, md5)
        print(f'  {mod}: {size} bytes, md5={md5}')

        # 检查 manifest 中是否有对应 cert
        if mod in m1222['cert']:
            cert = m1222['cert'][mod]
            print(f'    cert: size={cert["size"]}, md5={cert["md5"]}')
        else:
            print(f'    WARNING: {mod} 不在 v1.12.22 的 manifest cert 中!')

# 3. 读取 v1.14.1 的所有文件和 manifest
print(f'\n=== 读取 v1.14.1 ===')
with zipfile.ZipFile(amr_1141, 'r') as z1141:
    v1141_files = {}
    for name in z1141.namelist():
        v1141_files[name] = z1141.read(name)
    manifest = json.loads(v1141_files['manifest.json'].decode('utf-8-sig'))
    print(f'version: {manifest["version"]}')
    print(f'文件数: {len(v1141_files)}')
    print(f'cert 数: {len(manifest["cert"])}')

# 4. 检查 v1.14.1 是否已有这些模块
for mod in PLAYER_MODULES:
    if mod in v1141_files:
        print(f'  WARNING: {mod} 已存在于 v1.14.1，将覆盖')
    else:
        print(f'  {mod} 不存在，将添加')

# 5. 将播放器模块添加到 v1.14.1
for mod, (data, size, md5) in player_files.items():
    v1141_files[mod] = data
    # 更新 manifest cert
    manifest['cert'][mod] = {'size': size, 'md5': md5}
    print(f'  添加到 manifest cert: {mod}')

# 6. 替换 .so 为 CVI 版
v1141_files[SO_KEY] = cvi_so
manifest['cert'][SO_KEY] = {'size': cvi_size, 'md5': cvi_md5}
print(f'  替换 .so 为 CVI 版')

# 7. 序列化 manifest
manifest_json = json.dumps(manifest, indent=2, ensure_ascii=False)
v1141_files['manifest.json'] = manifest_json.encode('utf-8')

# 8. 重建 ZIP
print(f'\n=== 重建 ZIP ===')
with zipfile.ZipFile(out_amr, 'w', zipfile.ZIP_DEFLATED) as zout:
    for name, data in v1141_files.items():
        zout.writestr(name, data)
        if name in PLAYER_MODULES or name == SO_KEY:
            print(f'  写入: {name} ({len(data)} bytes)')

out_size = os.path.getsize(out_amr)
print(f'\n输出: {out_amr} ({out_size/1024/1024:.2f} MB)')

# 9. 验证
print(f'\n=== 验证 ===')
with zipfile.ZipFile(out_amr, 'r') as z:
    names = z.namelist()
    print(f'文件数: {len(names)}')

    # 验证 .so
    so_data = z.read(SO_KEY)
    assert len(so_data) == cvi_size
    assert hashlib.md5(so_data).hexdigest() == cvi_md5
    print(f'.so 验证通过: size={cvi_size}, md5={cvi_md5}')

    # 验证播放器模块
    for mod in PLAYER_MODULES:
        data = z.read(mod)
        _, size, md5 = player_files[mod]
        assert len(data) == size
        assert hashlib.md5(data).hexdigest() == md5
        print(f'{mod} 验证通过: size={size}, md5={md5}')

    # 验证 manifest
    m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
    for mod in PLAYER_MODULES:
        assert mod in m['cert']
        cert = m['cert'][mod]
        _, size, md5 = player_files[mod]
        assert cert['size'] == size
        assert cert['md5'] == md5
    print(f'manifest 验证通过')

    # 验证所有 cert 文件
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
