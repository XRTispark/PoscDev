
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import zipfile, json, hashlib, os, struct

out_amr = 'releases/cvi/loli_cvi_v1.15.0.amr'
cvi_so_path = 'libs/installed_cvi_original.so'
SO_KEY = 'libs/libjsapi_bridge.so'

print('=' * 60)
print('v1.15.0 CVI 移植版 最终验证')
print('=' * 60)

with open(cvi_so_path, 'rb') as f:
    cvi_so = f.read()
cvi_size = len(cvi_so)
cvi_md5 = hashlib.md5(cvi_so).hexdigest()

file_size = os.path.getsize(out_amr)
print(f'\n📦 输出文件: {out_amr}')
print(f'   大小: {file_size:,} bytes ({file_size/1024/1024:.2f} MB)')

with zipfile.ZipFile(out_amr, 'r') as z:
    names = z.namelist()
    manifest = json.loads(z.read('manifest.json').decode('utf-8-sig'))
    
    print(f'\n📋 基本信息')
    print(f'   appName: {manifest["appName"]}')
    print(f'   appid:   {manifest["appid"]}')
    print(f'   version: {manifest["version"]}')
    print(f'   文件数: {len(names)}')
    print(f'   cert 数: {len(manifest["cert"])}')

    # 验证 .so
    print(f'\n🔧 .so 验证')
    so_data = z.read(SO_KEY)
    so_size = len(so_data)
    so_md5 = hashlib.md5(so_data).hexdigest()
    
    ei_class = so_data[4]
    ei_data = so_data[5]
    e_machine = struct.unpack('<H', so_data[18:20])[0] if ei_data == 1 else struct.unpack('>H', so_data[18:20])[0]
    
    bits = '32-bit' if ei_class == 1 else '64-bit'
    machines = {0x28: 'ARM (32-bit)', 0xB7: 'AArch64 (64-bit)'}
    mach_name = machines.get(e_machine, f'unknown(0x{e_machine:x})')
    
    size_ok = so_size == cvi_size
    md5_ok = so_md5 == cvi_md5
    bits_ok = ei_class == 1  # 32-bit
    
    print(f'   大小: {so_size:,} bytes — {"✅" if size_ok else "❌"} (期望 {cvi_size:,})')
    print(f'   MD5:  {so_md5} — {"✅" if md5_ok else "❌"}')
    print(f'   架构: {bits} / {mach_name} — {"✅" if bits_ok else "❌"}')
    
    cert = manifest['cert'][SO_KEY]
    cert_size_ok = cert['size'] == cvi_size
    cert_md5_ok = cert['md5'] == cvi_md5
    print(f'   manifest cert size: {cert["size"]} — {"✅" if cert_size_ok else "❌"}')
    print(f'   manifest cert md5:  {cert["md5"]} — {"✅" if cert_md5_ok else "❌"}')

    # 全文件校验
    print(f'\n✅ 全文件校验 ({len(manifest["cert"])} 个)')
    all_ok = True
    passed = 0
    failed = []
    for fname, fc in manifest['cert'].items():
        if fname not in names:
            all_ok = False
            failed.append(f'{fname} (缺失)')
            continue
        data = z.read(fname)
        if len(data) != fc['size'] or hashlib.md5(data).hexdigest() != fc['md5']:
            all_ok = False
            failed.append(fname)
        else:
            passed += 1
    
    if all_ok:
        print(f'   全部 {passed} 个文件校验通过 ✅')
    else:
        print(f'   通过: {passed}, 失败: {len(failed)} ❌')
        for f in failed[:5]:
            print(f'     - {f}')

    # JS 模块数量确认
    js_bins = [n for n in names if n.endswith('.js.bin')]
    print(f'\n📜 JS 模块: {len(js_bins)} 个')

    # 图片资源
    images = [n for n in names if n.startswith('images/')]
    print(f'🖼️  图片资源: {len(images)} 个')
    
    # rime 文件
    rime_files = [n for n in names if n.startswith('rime/')]
    print(f'⌨️  RIME 文件: {len(rime_files)} 个')
    
    # 原生库
    so_files = [n for n in names if n.endswith('.so')]
    print(f'🔧 原生库: {len(so_files)} 个')
    for so in sorted(so_files):
        data = z.read(so)
        ei = data[4]
        b = '32-bit' if ei == 1 else '64-bit'
        print(f'    - {so} ({len(data):,} B, {b})')

overall_ok = size_ok and md5_ok and bits_ok and cert_size_ok and cert_md5_ok and all_ok
print(f'\n' + '=' * 60)
print(f'最终结果: {"✅ 移植成功，全部验证通过" if overall_ok else "❌ 验证失败"}')
print('=' * 60)

if overall_ok:
    print(f'\n安装命令:')
    print(f'  adb push "releases/cvi/loli_cvi_v1.15.0.amr" /tmp/tool_install.amr')
    print(f'  adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/tool_install.amr"')
