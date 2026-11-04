
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import zipfile, json, hashlib, os, struct, re

src_amr = 'releases/x7p/loli_v1.15.0.amr'
cvi_so_path = 'libs/installed_cvi_original.so'
out_amr = 'releases/cvi/loli_cvi_v1.15.0.amr'
SO_KEY = 'libs/libjsapi_bridge.so'

print('=' * 60)
print('LoliCVi v1.15.0 完整分析报告')
print('=' * 60)

file_size = os.path.getsize(src_amr)
print(f'\n📦 包文件: {src_amr}')
print(f'   大小: {file_size:,} bytes ({file_size/1024/1024:.2f} MB)')

# 读取 CVI .so 参考
with open(cvi_so_path, 'rb') as f:
    cvi_so = f.read()
cvi_size = len(cvi_so)
cvi_md5 = hashlib.md5(cvi_so).hexdigest()

with zipfile.ZipFile(src_amr, 'r') as z:
    names = z.namelist()
    manifest = json.loads(z.read('manifest.json').decode('utf-8-sig'))
    
    print(f'\n📋 基本信息')
    print(f'   appName: {manifest["appName"]}')
    print(f'   appid:   {manifest["appid"]}')
    print(f'   version: {manifest["version"]}')
    print(f'   文件数: {len(names)}')
    print(f'   cert 数: {len(manifest["cert"])}')

    # 分析所有 .so 文件
    print(f'\n🔧 原生库分析 (.so)')
    so_files = [n for n in names if n.endswith('.so')]
    for so in sorted(so_files):
        data = z.read(so)
        size = len(data)
        
        # ELF 解析
        if data[:4] == b'\x7fELF':
            ei_class = data[4]  # 1=32bit, 2=64bit
            ei_data = data[5]   # 1=LE, 2=BE
            e_machine = struct.unpack('<H', data[18:20])[0] if ei_data == 1 else struct.unpack('>H', data[18:20])[0]
            
            bits = '32-bit' if ei_class == 1 else '64-bit'
            endian = 'LE' if ei_data == 1 else 'BE'
            
            # 常见机器码
            machines = {
                0x28: 'ARM',
                0xB7: 'AArch64 (ARM64)',
                0x03: 'x86',
                0x3E: 'x86-64',
            }
            mach_name = machines.get(e_machine, f'unknown(0x{e_machine:x})')
            
            md5 = hashlib.md5(data).hexdigest()
            
            # 检查 CVI .so 匹配
            is_cvi_match = md5 == cvi_md5
            
            status = '✅ CVI' if is_cvi_match else '⚠️ 需替换' if ei_class == 2 else '❓ 32-bit'
            print(f'   {so}')
            print(f'     大小: {size:,} bytes ({size/1024/1024:.2f} MB)')
            print(f'     架构: {bits} {endian} / {mach_name}')
            print(f'     MD5:  {md5}')
            print(f'     状态: {status}')
        else:
            print(f'   {so} — 非 ELF 文件')

    # 完整性校验
    print(f'\n✅ 文件完整性校验')
    all_ok = True
    bad_files = []
    for fname, cert in manifest['cert'].items():
        try:
            data = z.read(fname)
            if len(data) != cert['size'] or hashlib.md5(data).hexdigest() != cert['md5']:
                all_ok = False
                bad_files.append(fname)
        except KeyError:
            all_ok = False
            bad_files.append(f'{fname} (缺失)')
    
    if all_ok:
        print(f'   全部 {len(manifest["cert"])} 个文件校验通过 ✅')
    else:
        print(f'   {len(bad_files)} 个文件有问题 ❌')
        for f in bad_files[:5]:
            print(f'     - {f}')
        if len(bad_files) > 5:
            print(f'     ... 还有 {len(bad_files)-5} 个')

    # JS 模块分析
    print(f'\n📜 JS 模块列表')
    js_bins = [n for n in names if n.endswith('.js.bin')]
    print(f'   共 {len(js_bins)} 个 JS 模块')
    
    # 按大小排序
    js_sizes = []
    for jb in js_bins:
        info = z.getinfo(jb)
        js_sizes.append((jb, info.file_size))
    js_sizes.sort(key=lambda x: -x[1])
    
    print(f'\n   前 20 大模块:')
    for name, size in js_sizes[:20]:
        print(f'     {size:>8,} B  {name}')

    # 检查所有资源文件
    print(f'\n🖼️ 资源文件')
    other_files = [n for n in names if not n.endswith('.js.bin') 
                   and not n.endswith('.so') 
                   and n != 'manifest.json'
                   and not n.startswith('rime/')]
    for f in sorted(other_files):
        info = z.getinfo(f)
        print(f'   {info.file_size:>8,} B  {f}')

    # 检查 RIME 目录
    rime_files = [n for n in names if n.startswith('rime/')]
    if rime_files:
        print(f'\n⌨️  RIME 输入法文件: {len(rime_files)} 个')
        rime_size = sum(z.getinfo(f).file_size for f in rime_files)
        print(f'   总大小: {rime_size:,} bytes ({rime_size/1024/1024:.2f} MB)')
        for f in sorted(rime_files)[:10]:
            info = z.getinfo(f)
            print(f'   {info.file_size:>8,} B  {f}')
        if len(rime_files) > 10:
            print(f'   ... 还有 {len(rime_files)-10} 个')

    # 检查 cert 与实际文件一致性
    print(f'\n🔍 Manifest vs 实际文件')
    cert_names = set(manifest['cert'].keys())
    actual_names = set(names) - {'manifest.json'}
    
    only_in_cert = cert_names - actual_names
    only_in_zip = actual_names - cert_names
    
    if only_in_cert:
        print(f'   仅在 manifest 中: {len(only_in_cert)} 个 ❌')
        for f in sorted(only_in_cert)[:5]:
            print(f'     - {f}')
    else:
        print(f'   manifest 所有文件都存在 ✅')
    
    if only_in_zip:
        print(f'   仅在 ZIP 中 (无 cert): {len(only_in_zip)} 个')
        for f in sorted(only_in_zip)[:5]:
            info = z.getinfo(f)
            print(f'     - {f} ({info.file_size} B)')
    else:
        print(f'   所有 ZIP 文件都在 manifest 中 ✅')

print(f'\n' + '=' * 60)
print('移植可行性评估')
print('=' * 60)

# 重新读取 .so 做深度检查
with zipfile.ZipFile(src_amr, 'r') as z:
    so_data = z.read(SO_KEY)
    
    # 检查是否有 DeviceIdentity 相关引用
    so_text = so_data.decode('utf-8', errors='replace')
    device_id_refs = re.findall(r'DeviceIdentity|device_identity|deviceIdentity', so_text)
    
    # 检查 JS 中是否引用 DeviceIdentity
    js_bins = [n for n in z.namelist() if n.endswith('.js.bin')]
    js_device_refs = []
    for jb in js_bins:
        data = z.read(jb)
        text = data.decode('utf-8', errors='replace')
        if 'DeviceIdentity' in text or 'deviceIdentity' in text:
            count = text.count('DeviceIdentity') + text.count('deviceIdentity')
            js_device_refs.append((jb, count))

print(f'\n🔐 DeviceIdentity 依赖检查')
print(f'   .so 中引用: {len(device_id_refs)} 处')
if js_device_refs:
    print(f'   JS 模块中引用:')
    for jb, count in js_device_refs:
        print(f'     {jb}: {count} 处')
else:
    print(f'   JS 模块中引用: 无 ✅')

# 检查网络相关模块
print(f'\n🌐 网络模块检查')
network_keywords = ['libcurl', 'CurlRuntime', 'FetchBridge', 'WebSocket', 'http', 'socket']
for kw in network_keywords:
    count = so_text.count(kw)
    if count > 0:
        print(f'   {kw}: {count} 处')

# 检查 CVI .so 中是否有对应模块
cvi_text = cvi_so.decode('utf-8', errors='replace')
print(f'\n🔧 CVI .so 网络能力验证')
for kw in ['CurlRuntime', 'libcurl', 'FetchBridge', 'WebSocket']:
    count = cvi_text.count(kw)
    status = '✅' if count > 0 else '❌'
    print(f'   {status} {kw}: {count} 处')

print(f'\n📊 移植结论')
print(f'   主库类型: libjsapi_bridge.so (标准桥接)')
print(f'   原生库数量: {len(so_files)}')
print(f'   DeviceIdentity: {"有依赖" if js_device_refs else "无依赖"}')
print(f'   ZIP 完整性: {"完整" if all_ok else "不完整"}')
print(f'   可移植性: ✅ 可以移植' if all_ok and not js_device_refs and len(so_files) == 1 else f'   可移植性: ⚠️ 需要评估')

print(f'\n' + '=' * 60)
