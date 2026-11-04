---
name: "cvi-amr-port"
description: "将有道词典笔 X7P (RK-GST/ARM64) 的 .amr miniapp 移植到 S6P (CVI/ARM32) 架构。当用户要求修改/移植/转换某个 .amr 文件以支持 CVI 架构时调用。"
---

# CVI AMR 移植工具

将有道词典笔 X7P (RK-GST / ARM64) 的 `.amr` miniapp 移植到 S6P (CVI / ARM32) 架构。

## 何时使用

当用户说以下任意一种情况时，立即调用本 skill：

- "修改 xxx.amr"
- "移植 xxx.amr"
- "将 xxx 转为 CVI 版"
- "CVI 版 xxx"
- "让 xxx 支持 S6P"

## 前置条件

工作目录下必须存在以下文件：

| 文件 | 说明 |
|------|------|
| `libs/installed_cvi_original.so` | CVI 版 `libjsapi_bridge.so`（9.4MB，MD5: `0bc8ebefa1202e48df374217995d1a12`） |

## 移植流程

### 第一步：分析包结构

读取目标 `.amr`，确认：

1. ZIP 是否完整（能否正常打开，有无中央目录）
2. `libjsapi_bridge.so` 的大小、MD5、架构（32-bit vs 64-bit）
3. `manifest.json` 中的 cert 条目数
4. appName / appid / version
5. 所有 cert 文件是否完整（大小+MD5 校验）

**判断标准：**
- 完整 ZIP：`zipfile.ZipFile` 正常打开，所有 cert 文件校验通过 → 使用「标准模式」
- 截断 ZIP：缺少中央目录或部分文件不完整 → 使用「截断模式」

### 第二步：判断是否可移植

**可移植（使用 libjsapi_bridge.so 的应用）：**
- LoliCVi 系列（appid 8001687764241341）
- 任何使用 `libs/libjsapi_bridge.so` 作为原生桥接的应用

**不可移植（直接告知用户原因）：**
- 使用 `libjsapi_cloudbrowser.so`（云浏览器专用库）
- 使用 `libjsapi_browser.so`（WPE 浏览器引擎）
- 依赖 `DeviceIdentity` 模块但 CVI .so 中不存在该模块
- 全部为 ARM64 原生库（如完整 WebKit / GStreamer / Mali GPU 驱动）

不可移植时，简要说明原因并指出需要什么（如 CVI 版对应 .so、源码重编译等）。

### 第三步：标准模式移植（完整 ZIP）

对于 ZIP 完整、所有文件校验通过的包：

```python
import zipfile, json, hashlib, os

src_amr = 'xxx.amr'
cvi_so_path = 'libs/installed_cvi_original.so'
out_amr = 'xxx_cvi.amr'
SO_KEY = 'libs/libjsapi_bridge.so'

# 读取 CVI .so
with open(cvi_so_path, 'rb') as f:
    cvi_so = f.read()
cvi_size = len(cvi_so)
cvi_md5 = hashlib.md5(cvi_so).hexdigest()

# 读取并更新 manifest
with zipfile.ZipFile(src_amr, 'r') as zin:
    manifest = json.loads(zin.read('manifest.json').decode('utf-8-sig'))

manifest['cert'][SO_KEY]['size'] = cvi_size
manifest['cert'][SO_KEY]['md5'] = cvi_md5
new_manifest = json.dumps(manifest, indent=2, ensure_ascii=False)

# 重建
with zipfile.ZipFile(src_amr, 'r') as zin:
    with zipfile.ZipFile(out_amr, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            if item.filename == SO_KEY:
                zout.writestr(item.filename, cvi_so)
            elif item.filename == 'manifest.json':
                zout.writestr(item.filename, new_manifest)
            else:
                zout.writestr(item, zin.read(item.filename))
```

### 第四步：截断模式移植（不完整 ZIP）

对于 ZIP 截断、缺少中央目录的包：

1. 用 7-Zip 提取所有可读文件到临时目录
2. 读取 `manifest.json`
3. 对比 manifest 中的 cert 列表和实际提取出的文件
4. 从 manifest 的 cert 中**移除缺失/截断的文件条目**
5. 替换 `libjsapi_bridge.so` 为 CVI 版
6. 用提取的完整文件 + CVI .so + 更新后的 manifest 重建 ZIP

```python
import subprocess, shutil, os

sevenzip = r'C:\Program Files\7-Zip\7z.exe'
extract_dir = '_extract_temp'

if os.path.exists(extract_dir):
    shutil.rmtree(extract_dir)

subprocess.run(
    [sevenzip, 'x', src_amr, f'-o{extract_dir}', '-y'],
    capture_output=True, text=True, timeout=120
)
```

重建时遍历 `extract_dir`，只包含实际存在且大小匹配的文件。

### 第五步：验证

输出文件生成后，必须验证：

1. ZIP 可正常打开
2. `libs/libjsapi_bridge.so` 大小 = 9477652，MD5 = `0bc8ebefa1202e48df374217995d1a12`
3. `manifest.json` 中 cert 条目与 .so 一致
4. 所有 cert 文件大小和 MD5 校验通过

### 第六步：输出结果

向用户报告：

- 输出文件路径（使用 `computer://` 链接格式）
- 修改摘要表格（原始 .so vs CVI .so 的大小/MD5/架构）
- 文件数、appid、version 是否变化
- adb 安装命令

## 输出模板

```
移植完成。[xxx_cvi.amr](computer://path/xxx_cvi.amr) 已生成并验证通过。

## 修改摘要

| 项目 | 原始（X7P） | 修改后（CVI） |
|------|------------|--------------|
| .so 大小 | xxx | 9,477,652 (9.04MB) |
| .so MD5 | xxx | 0bc8ebefa1202e48df374217995d1a12 |
| .so 架构 | ELF 64-bit | ELF 32-bit |
| 输出大小 | xxx MB | xxx MB |
| 文件数 | xxx | xxx |
| appid | xxx | 不变 |
| version | xxx | 不变 |

安装命令：
```bash
adb push "path/xxx_cvi.amr" /tmp/tool_install.amr
adb shell "LD_LIBRARY_PATH=/oem/YoudaoDictPen/output/libs /usr/bin/miniapp_cli install /tmp/tool_install.amr"
```
```

## CVI .so 参考参数

| 参数 | 值 |
|------|-----|
| 大小 | 9,477,652 字节 (9.04 MB) |
| MD5 | `0bc8ebefa1202e48df374217995d1a12` |
| 架构 | ELF 32-bit LE (ARM) |
| 源文件 | `libs/installed_cvi_original.so` |

## 常见问题

**Q: 安装后提示「设备身份模块不可用」？**
A: 该应用依赖 `DeviceIdentity` 原生模块，但 CVI 版 `libjsapi_bridge.so` 不包含此模块。无法通过简单替换 .so 解决，需要对应应用的 CVI 原版 .so。

**Q: 安装失败 install failed: 2？**
A: 通常是 manifest 校验不通过。检查：1) .so 大小/MD5 是否与 manifest cert 一致；2) manifest 中是否引用了不存在的文件。

**Q: 网络不可用？**
A: 确认使用的是正确的 CVI 版 .so（9.4MB，不是 2.2MB 精简版）。CVI 版使用动态 libcurl 加载，精简版缺少完整网络栈。
