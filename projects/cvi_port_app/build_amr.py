#!/usr/bin/env python3
# -*- coding: utf-8 -*-

# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

"""
构建 CVI 移植工具 .amr 包
使用 QuickJS 源码模式（设备可直接执行 .js）
"""
import os
import sys
import json
import hashlib
import zipfile
import shutil

# 配置
APP_NAME = "CVI移植工具"
APP_ID = "8001799999999999"
VERSION = "1.0.0"
ICON_NAME = "icon.png"

SRC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src')
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_AMR = os.path.join(OUT_DIR, 'projects/cvi_port_tool.amr')

CVI_SO_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'libs/installed_cvi_original.so')
CVI_SO_DEST_NAME = 'cvi_bridge.so'


def build_icon():
    """创建一个简单的图标（1x1 像素 PNG）"""
    # 最小合法 PNG (1x1 红色)
    import struct
    import zlib

    def make_png(r, g, b):
        # PNG signature
        sig = b'\x89PNG\r\n\x1a\n'

        # IHDR chunk
        ihdr_data = struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0)  # 1x1, 8bit, RGB
        ihdr_crc = zlib.crc32(b'IHDR' + ihdr_data) & 0xffffffff
        ihdr = struct.pack('>I', 13) + b'IHDR' + ihdr_data + struct.pack('>I', ihdr_crc)

        # IDAT chunk
        raw = b'\x00' + bytes([r, g, b])  # filter byte + RGB
        compressed = zlib.compress(raw)
        idat_crc = zlib.crc32(b'IDAT' + compressed) & 0xffffffff
        idat = struct.pack('>I', len(compressed)) + b'IDAT' + compressed + struct.pack('>I', idat_crc)

        # IEND chunk
        iend_crc = zlib.crc32(b'IEND') & 0xffffffff
        iend = struct.pack('>I', 0) + b'IEND' + struct.pack('>I', iend_crc)

        return sig + ihdr + idat + iend

    icon_path = os.path.join(SRC_DIR, ICON_NAME)
    if not os.path.exists(icon_path):
        with open(icon_path, 'wb') as f:
            f.write(make_png(233, 69, 96))  # #e94560 红色
    return icon_path


def collect_files():
    """收集所有需要打包的文件"""
    files = {}  # path_in_zip -> local_path

    # 收集 src 下的所有文件
    for root, dirs, filenames in os.walk(SRC_DIR):
        for fname in filenames:
            fp = os.path.join(root, fname)
            rel = os.path.relpath(fp, SRC_DIR).replace('\\', '/')
            # 跳过 .vue .less 文件（源码）
            if rel.endswith('.vue') or rel.endswith('.less'):
                continue
            files[rel] = fp

    # 添加 CVI .so（放在 libs/ 下，作为应用资源，不是运行时库）
    # 注意：应用运行时的 libjsapi_bridge.so 由系统提供
    # 我们的 cvi_bridge.so 是用来替换目标 .amr 的工具文件
    if os.path.exists(CVI_SO_SRC):
        files['libs/' + CVI_SO_DEST_NAME] = CVI_SO_SRC
    else:
        print(f'警告: 未找到 CVI .so: {CVI_SO_SRC}')

    return files


def build_manifest(files):
    """构建 manifest.json"""
    cert = {}
    for zip_path, local_path in sorted(files.items()):
        with open(local_path, 'rb') as f:
            data = f.read()
        cert[zip_path] = {
            'size': len(data),
            'md5': hashlib.md5(data).hexdigest()
        }

    manifest = {
        'appName': APP_NAME,
        'version': VERSION,
        'appid': APP_ID,
        'icon': ICON_NAME,
        'cert': cert
    }
    return manifest


def build_amr():
    """构建 .amr 文件"""
    print(f'构建 {APP_NAME} v{VERSION}')
    print(f'appid: {APP_ID}')
    print()

    # 构建图标
    build_icon()
    print('✓ 图标已生成')

    # 收集文件
    files = collect_files()
    print(f'✓ 收集到 {len(files)} 个文件')
    for f in sorted(files.keys()):
        size = os.path.getsize(files[f])
        print(f'    {f} ({size} bytes)')

    # 构建 manifest
    manifest = build_manifest(files)
    manifest_json = json.dumps(manifest, indent=2, ensure_ascii=False)
    print(f'\n✓ manifest 构建完成 ({len(manifest["cert"])} 个 cert 条目)')

    # 打包
    print(f'\n打包 {OUT_AMR}...')
    with zipfile.ZipFile(OUT_AMR, 'w', zipfile.ZIP_DEFLATED) as zout:
        # 先写 manifest
        zout.writestr('manifest.json', manifest_json)

        # 写其他文件
        for zip_path, local_path in sorted(files.items()):
            with open(local_path, 'rb') as f:
                zout.writestr(zip_path, f.read())

    out_size = os.path.getsize(OUT_AMR)
    print(f'✓ 打包完成 ({out_size/1024/1024:.2f} MB)')

    # 验证
    print('\n验证输出...')
    with zipfile.ZipFile(OUT_AMR, 'r') as z:
        names = z.namelist()
        print(f'  文件数: {len(names)}')

        # 验证 manifest
        m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
        assert m['appName'] == APP_NAME
        assert m['appid'] == APP_ID
        assert m['version'] == VERSION
        print(f'  manifest: OK')

        # 验证所有 cert
        cert = m.get('cert', {})
        passed = 0
        failed = []
        for fname, fc in cert.items():
            if fname not in names:
                failed.append(f'{fname} (缺失)')
                continue
            data = z.read(fname)
            if len(data) != fc['size'] or hashlib.md5(data).hexdigest() != fc['md5']:
                failed.append(fname)
            else:
                passed += 1

        if failed:
            print(f'  校验失败: {len(failed)} 个文件')
            for f in failed[:5]:
                print(f'    ✗ {f}')
            return False
        else:
            print(f'  全部 {passed} 个文件校验通过 ✓')

    print(f'\n✅ 构建成功!')
    print(f'   输出: {OUT_AMR}')
    print(f'   大小: {out_size/1024/1024:.2f} MB')
    return True


if __name__ == '__main__':
    success = build_amr()
    sys.exit(0 if success else 1)
