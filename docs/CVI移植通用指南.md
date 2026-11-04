# LoliCVi X7P 转 CVI 架构通用修改指南

## 背景

有道词典笔存在两种硬件架构：

| 架构 | 设备 | CPU | .so 位数 |
|------|------|-----|---------|
| RK-GST | X7P | ARM64 (AArch64) | 64 位 |
| CVI | S6P | ARM32 | 32 位 |

LoliCVi 系列应用原始包针对 X7P 的 RK-GST 架构编译，需替换原生库 `libjsapi_bridge.so` 为 CVI 版本才能在 S6P 上运行。

## 前置条件

### CVI 版 .so 文件

从 S6P 设备上已安装的 CVI 原版应用中提取（仅需一次）：

```bash
# 设备上已安装的 CVI 应用 appid: 8001768662037876
adb shell "find /oem/YoudaoDictPen -name 'libjsapi_bridge.so' 2>/dev/null"
adb pull /oem/YoudaoDictPen/.../libjsapi_bridge.so installed_cvi_original.so
```

CVI 版 .so 文件特征：

```
文件名: libjsapi_bridge.so
大小:   9,477,652 bytes (9.04 MB)
MD5:    0bc8ebefa1202e48df374217995d1a12
架构:   ELF 32-bit LSB shared object, ARM, EABI5
```

### 工具

- Python 3.x（内置 zipfile、json、hashlib）
- 7-Zip（处理截断的 ZIP 文件）
- ADB（安装到设备）

---

## 通用修改步骤

### 第一步：分析原始 .amr 文件

```python
import zipfile, json, hashlib

amr_path = 'loli_vX.X.X.amr'

try:
    with zipfile.ZipFile(amr_path, 'r') as z:
        # 列出文件
        for info in z.infolist():
            print(f'{info.filename:60s} {info.file_size:>10d}')

        # 读取 manifest
        manifest_raw = z.read('manifest.json')
        manifest = json.loads(manifest_raw.decode('utf-8-sig'))

        print(f'appid: {manifest["appid"]}')
        print(f'version: {manifest["version"]}')

        # 查看 .so 信息
        so_key = 'libs/libjsapi_bridge.so'
        if so_key in manifest['cert']:
            cert = manifest['cert'][so_key]
            print(f'.so manifest: size={cert["size"]}, md5={cert["md5"]}')

        # 验证 .so 实际值
        for f in z.infolist():
            if f.filename.endswith('.so'):
                data = z.read(f.filename)
                md5 = hashlib.md5(data).hexdigest()
                print(f'.so actual:   size={f.file_size}, md5={md5}')

        # 检查 BOM
        print(f'manifest BOM: {manifest_raw[:3] == bytes([0xEF,0xBB,0xBF])}')

except zipfile.BadZipFile as e:
    print(f'ZIP 损坏: {e}')
    # 需要走 7-Zip 提取流程
```

### 第二步：判断 ZIP 完整性

| 情况 | 表现 | 处理方式 |
|------|------|---------|
| ZIP 完整 | `zipfile` 正常读取 | 直接用 Python 重建 |
| ZIP 截断 | `BadZipFile` 异常 | 用 7-Zip 提取后从目录重建 |

#### ZIP 完整时的检查

```python
# 正常 ZIP：所有文件可读，.so 完整
# 检查 .so 实际大小是否与 manifest 一致
```

#### ZIP 截断时的检查

```python
import struct

with open(amr_path, 'rb') as f:
    f.seek(0, 2)
    file_size = f.tell()
    f.seek(max(0, file_size - 65536), 0)
    data = f.read()
    eocd_pos = data.rfind(b'PK\x05\x06')
    if eocd_pos < 0:
        print('未找到 EOCD → ZIP 被截断')
```

### 第三步：提取文件

#### 情况 A：ZIP 完整

直接用 Python `zipfile` 读取，无需提取到磁盘。

#### 情况 B：ZIP 截断

用 7-Zip 提取（7-Zip 能从 Local File Header 恢复数据）：

```bash
# Windows
"C:\Program Files\7-Zip\7z.exe" x "loli_vX.X.X.amr" -o"vXXX_extracted" -y
```

提取后检查哪些文件不完整（通常是被截断的最后一个文件）：

```python
import os

extracted_dir = 'vXXX_extracted'
manifest = json.loads(open(f'{extracted_dir}/manifest.json', 'rb').read().decode('utf-8-sig'))

missing = []
for fname in manifest['cert']:
    fpath = os.path.join(extracted_dir, fname.replace('/', os.sep))
    if not os.path.isfile(fpath):
        missing.append(fname)
    else:
        actual_size = os.path.getsize(fpath)
        expected_size = manifest['cert'][fname]['size']
        if actual_size != expected_size:
            print(f'截断: {fname} (实际 {actual_size} / 期望 {expected_size})')

if missing:
    print(f'缺失文件: {missing}')
```

### 第四步：替换 .so 并更新 manifest

```python
import json, hashlib

# 读取 CVI .so
with open('installed_cvi_original.so', 'rb') as f:
    cvi_so = f.read()
cvi_size = len(cvi_so)
cvi_md5 = hashlib.md5(cvi_so).hexdigest()

# 更新 manifest
so_key = 'libs/libjsapi_bridge.so'
manifest['cert'][so_key]['size'] = cvi_size
manifest['cert'][so_key]['md5'] = cvi_md5
```

### 第五步：处理缺失文件（仅 ZIP 截断时）

如果 ZIP 截断导致某些文件缺失，需从 manifest 的 `cert` 中移除对应条目：

```python
# 移除所有缺失文件的 cert 条目
for fname in missing:
    if fname in manifest['cert']:
        del manifest['cert'][fname]
        print(f'移除 manifest 条目: {fname}')
```

> **注意：** 移除的文件如果是关键功能文件（如 .so、核心 JS 模块），对应功能将不可用。如果是许可证文本、输入法数据包等非核心文件，不影响主要功能。

### 第六步：重建 .amr 文件

#### 情况 A：ZIP 完整（直接从原始 ZIP 重建）

```python
import zipfile

src_amr = 'loli_vX.X.X.amr'
out_amr = 'loli_cvi_vX.X.X.amr'
new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)

with zipfile.ZipFile(src_amr, 'r') as zin:
    with zipfile.ZipFile(out_amr, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename == 'libs/libjsapi_bridge.so':
                zout.writestr(item.filename, cvi_so)
            elif item.filename == 'manifest.json':
                zout.writestr(item.filename, new_manifest)
            else:
                zout.writestr(item, zin.read(item.filename))
```

#### 情况 B：ZIP 截断（从提取目录重建）

```python
import zipfile, os

extracted_dir = 'vXXX_extracted'
out_amr = 'loli_cvi_vX.X.X.amr'
new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)

# 按 manifest cert 顺序收集文件
all_files = list(manifest['cert'].keys())
if 'manifest.json' not in all_files:
    all_files.append('manifest.json')
if 'ios_icon.png' not in all_files:
    all_files.append('ios_icon.png')

with zipfile.ZipFile(out_amr, 'w', zipfile.ZIP_DEFLATED) as zout:
    for fname in all_files:
        fpath = os.path.join(extracted_dir, fname.replace('/', os.sep))
        if fname == 'libs/libjsapi_bridge.so':
            zout.writestr(fname, cvi_so)
        elif fname == 'manifest.json':
            zout.writestr(fname, new_manifest)
        elif os.path.isfile(fpath):
            with open(fpath, 'rb') as f:
                zout.writestr(fname, f.read())
        else:
            print(f'警告: 文件不存在 {fname}')
```

### 第七步：验证输出

```python
import zipfile, json, hashlib

with zipfile.ZipFile(out_amr, 'r') as z:
    names = z.namelist()
    print(f'文件数: {len(names)}')

    # 验证 .so
    so_data = z.read('libs/libjsapi_bridge.so')
    assert len(so_data) == cvi_size, '.so 大小不匹配'
    assert hashlib.md5(so_data).hexdigest() == cvi_md5, '.so MD5 不匹配'

    # 验证 manifest
    m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
    cert = m['cert']['libs/libjsapi_bridge.so']
    assert cert['size'] == cvi_size, 'manifest .so size 不匹配'
    assert cert['md5'] == cvi_md5, 'manifest .so md5 不匹配'

    # 验证所有 cert 文件都存在
    missing = [k for k in m['cert'] if k not in names]
    if missing:
        print(f'警告: 缺少文件: {missing}')
    else:
        print('所有 cert 文件存在')

print('验证通过')
```

### 第八步：安装到设备

```bash
# 推送到设备
adb push loli_cvi_vX.X.X.amr /tmp/tool_install.amr

# 安装（必须设置 LD_LIBRARY_PATH）
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/tool_install.amr"
```

安装成功输出示例：

```
install success
```

安装失败排查：

| 错误 | 原因 | 解决 |
|------|------|------|
| `install failed: 2` | .so 校验失败 | 检查 manifest 中 size/md5 是否正确 |
| `install failed: 1` | 文件缺失 | 检查 ZIP 内文件是否完整 |
| 网络不通 | .so 版本不对 | 确认使用 9.4MB CVI 版 .so |

---

## 已处理的版本记录

| 版本 | 原始 ZIP | 输出文件 | 大小 | 文件数 | 备注 |
|------|---------|---------|------|--------|------|
| v1.12.103 | 截断 | loli_cvi_v1.12.103.amr | 17.58 MB | 126 | RIME 输入法数据包截断 |
| v1.12.106 | 完整 | loli_cvi_v1.12.106.amr | 3.75 MB | 111 | 直接替换 |
| v1.12.113 | 完整 | loli_cvi_v1.12.113.amr | 3.76 MB | 111 | 直接替换 |
| v1.12.115 | 完整 | loli_cvi_v1.12.115.amr | 5.68 MB | 111 | 直接替换 |
| v1.12.117 | 完整 | loli_cvi_v1.12.117.amr | 5.43 MB | 114 | 直接替换 |
| v1.12.136 | 截断 | loli_cvi_v1.12.136.amr | 5.44 MB | 111 | 移除 10 个 rime 许可文件 |

## 关键参数汇总

```
CVI .so 文件:
  路径:   libs/libjsapi_bridge.so
  大小:   9,477,652 bytes
  MD5:    0bc8ebefa1202e48df374217995d1a12

应用 appid: 8001687764241341
安装环境变量: LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs
安装器路径: /usr/bin/miniapp_cli
```

## 一键脚本模板

将以下脚本保存为 `rebuild_cvi.py`，修改 `SRC_AMR` 变量即可处理任意版本：

```python
#!/usr/bin/env python3
"""X7P .amr → CVI .amr 通用转换脚本"""
import zipfile, json, hashlib, os, struct, sys

# ===== 配置 =====
SRC_AMR = sys.argv[1] if len(sys.argv) > 1 else 'loli_v1.12.117.amr'
CVI_SO_PATH = 'libs/installed_cvi_original.so'
SEVEN_ZIP = r'C:\Program Files\7-Zip\7z.exe'

# 自动生成输出文件名
import re
m = re.match(r'(loli_v)([\d.]+)(\.amr)', SRC_AMR)
if m:
    OUT_AMR = f'loli_cvi_v{m.group(2)}.amr'
else:
    OUT_AMR = SRC_AMR.replace('.amr', '_cvi.amr')

SO_KEY = 'libs/libjsapi_bridge.so'

def main():
    # 读取 CVI .so
    with open(CVI_SO_PATH, 'rb') as f:
        cvi_so = f.read()
    cvi_size = len(cvi_so)
    cvi_md5 = hashlib.md5(cvi_so).hexdigest()
    print(f'CVI .so: size={cvi_size}, md5={cvi_md5}')

    # 尝试读取原始 ZIP
    zip_ok = True
    try:
        with zipfile.ZipFile(SRC_AMR, 'r') as z:
            z.namelist()
    except zipfile.BadZipFile:
        zip_ok = False
        print(f'ZIP 损坏，使用 7-Zip 提取')

    if zip_ok:
        rebuild_from_zip(SRC_AMR, cvi_so, cvi_size, cvi_md5)
    else:
        rebuild_from_extracted(SRC_AMR, cvi_so, cvi_size, cvi_md5)

    verify(OUT_AMR, cvi_size, cvi_md5)

def rebuild_from_zip(src, cvi_so, cvi_size, cvi_md5):
    """ZIP 完整：直接从原始 ZIP 重建"""
    with zipfile.ZipFile(src, 'r') as zin:
        manifest = json.loads(zin.read('manifest.json').decode('utf-8-sig'))

    print(f'appid: {manifest["appid"]}')
    print(f'version: {manifest["version"]}')

    old = manifest['cert'][SO_KEY]
    print(f'原 .so: size={old["size"]}, md5={old["md5"]}')
    manifest['cert'][SO_KEY]['size'] = cvi_size
    manifest['cert'][SO_KEY]['md5'] = cvi_md5

    new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)

    with zipfile.ZipFile(src, 'r') as zin:
        with zipfile.ZipFile(OUT_AMR, 'w', zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                if item.filename == SO_KEY:
                    zout.writestr(item.filename, cvi_so)
                elif item.filename == 'manifest.json':
                    zout.writestr(item.filename, new_manifest)
                else:
                    zout.writestr(item, zin.read(item.filename))
    print(f'输出: {OUT_AMR}')

def rebuild_from_extracted(src, cvi_so, cvi_size, cvi_md5):
    """ZIP 截断：7-Zip 提取后从目录重建"""
    import subprocess, shutil
    tmp_dir = '_extracted_tmp'
    if os.path.exists(tmp_dir):
        shutil.rmtree(tmp_dir)
    subprocess.run([SEVEN_ZIP, 'x', src, f'-o{tmp_dir}', '-y'],
                   capture_output=True)

    with open(os.path.join(tmp_dir, 'manifest.json'), 'rb') as f:
        manifest = json.loads(f.read().decode('utf-8-sig'))

    print(f'appid: {manifest["appid"]}')
    print(f'version: {manifest["version"]}')

    manifest['cert'][SO_KEY]['size'] = cvi_size
    manifest['cert'][SO_KEY]['md5'] = cvi_md5

    # 移除缺失文件
    missing = []
    for fname in list(manifest['cert'].keys()):
        if fname == SO_KEY:
            continue
        fpath = os.path.join(tmp_dir, fname.replace('/', os.sep))
        if not os.path.isfile(fpath):
            missing.append(fname)
            del manifest['cert'][fname]
    if missing:
        print(f'移除 {len(missing)} 个缺失文件: {missing}')

    new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)

    all_files = list(manifest['cert'].keys())
    if 'manifest.json' not in all_files:
        all_files.append('manifest.json')
    if 'ios_icon.png' not in all_files:
        all_files.append('ios_icon.png')

    with zipfile.ZipFile(OUT_AMR, 'w', zipfile.ZIP_DEFLATED) as zout:
        for fname in all_files:
            fpath = os.path.join(tmp_dir, fname.replace('/', os.sep))
            if fname == SO_KEY:
                zout.writestr(fname, cvi_so)
            elif fname == 'manifest.json':
                zout.writestr(fname, new_manifest)
            elif os.path.isfile(fpath):
                with open(fpath, 'rb') as f:
                    zout.writestr(fname, f.read())

    shutil.rmtree(tmp_dir)
    print(f'输出: {OUT_AMR}')

def verify(path, expected_size, expected_md5):
    """验证输出文件"""
    with zipfile.ZipFile(path, 'r') as z:
        names = z.namelist()
        print(f'文件数: {len(names)}')

        so_data = z.read(SO_KEY)
        assert len(so_data) == expected_size, '.so 大小不匹配!'
        assert hashlib.md5(so_data).hexdigest() == expected_md5, '.so MD5 不匹配!'

        m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
        cert = m['cert'][SO_KEY]
        assert cert['size'] == expected_size
        assert cert['md5'] == expected_md5

        missing = [k for k in m['cert'] if k not in names]
        assert not missing, f'缺少文件: {missing}'

    size_mb = os.path.getsize(path) / 1024 / 1024
    print(f'大小: {size_mb:.2f} MB')
    print('=== 验证通过! ===')

if __name__ == '__main__':
    main()
```

### 使用方式

```bash
# 处理任意版本
python tools/rebuild/rebuild_117.py
python tools/rebuild/rebuild_136.py

# 自动输出 loli_cvi_vX.X.X.amr
```

---

## 注意事项

1. **appid 保持不变**：始终使用 `8001687764241341`，不要修改
2. **manifest BOM**：读取时用 `utf-8-sig` 解码，写入时用 `utf-8` 编码
3. **.so 文件路径**：始终为 `libs/libjsapi_bridge.so`
4. **ZIP 压缩方式**：使用 `ZIP_DEFLATED`
5. **安装环境变量**：必须设置 `LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs`
6. **CVI .so 来源**：从设备上已安装的 CVI 原版应用（appid `8001768662037876`）提取，仅需一次
7. **截断 ZIP 处理**：7-Zip 能从 Local File Header 恢复数据，但最后一个文件可能不完整
8. **网络功能**：必须使用 9.4MB CVI 版 .so（含完整 libcurl 动态加载实现），2.xMB 版本会导致网络不通
