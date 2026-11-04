
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import os, struct

amr_path = 'releases/cvi/8001779591038449.amr'
file_size = os.path.getsize(amr_path)
print(f'文件大小: {file_size} bytes ({file_size/1024/1024:.2f} MB)')

with open(amr_path, 'rb') as f:
    # 检查文件头
    header = f.read(8)
    print(f'文件头: {header.hex()} ({header[:4]})')
    is_zip = header[:4] == b'PK\x03\x04'
    print(f'是 ZIP 文件: {is_zip}')

    if is_zip:
        # 读取第一个 Local File Header
        print(f'\n=== 第一个 Local File Header ===')
        f.seek(0)
        data = f.read(30)
        version, flags, method = struct.unpack('<HHH', data[4:10])
        fname_len, extra_len = struct.unpack('<HH', data[26:30])
        fname = f.read(fname_len).decode('utf-8', errors='replace')
        print(f'  版本: {version}')
        print(f'  标志: {flags}')
        print(f'  压缩方法: {method} ({"存储" if method==0 else "Deflate" if method==8 else str(method)})')
        print(f'  文件名: {fname}')
        print(f'  额外字段长度: {extra_len}')

    # 检查文件尾部是否有 EOCD (End of Central Directory)
    print(f'\n=== 检查 EOCD ===')
    f.seek(max(0, file_size - 65536), 0)
    tail = f.read()

    eocd_pos = tail.rfind(b'PK\x05\x06')
    if eocd_pos >= 0:
        abs_pos = max(0, file_size - 65536) + eocd_pos
        print(f'找到 EOCD at offset {abs_pos} (距文件尾 {file_size - abs_pos} bytes)')
        # 解析 EOCD
        f.seek(abs_pos)
        eocd = f.read(22)
        disk_num, cd_disk, cd_entries_disk, cd_entries, cd_size, cd_offset = struct.unpack('<HHHHII', eocd[4:22])
        print(f'  中央目录条目数: {cd_entries}')
        print(f'  中央目录偏移: {cd_offset}')
        print(f'  中央目录大小: {cd_size}')
    else:
        print('未找到 EOCD → ZIP 被截断')

        # 检查文件尾部内容
        print(f'\n=== 文件尾部 64 bytes ===')
        f.seek(max(0, file_size - 64), 0)
        tail_data = f.read()
        printable = ''.join(chr(b) if 32 <= b < 127 else '.' for b in tail_data)
        print(f'  {tail_data[:32].hex()}')
        print(f'  {printable[:32]}')
        print(f'  {tail_data[32:64].hex()}')
        print(f'  {printable[32:64]}')

    # 搜索所有 Local File Header 来推断文件列表
    if is_zip:
        print(f'\n=== 扫描 Local File Headers ===')
        f.seek(0)
        found_files = []
        pos = 0
        while pos < file_size:
            f.seek(pos)
            sig = f.read(4)
            if sig != b'PK\x03\x04':
                break
            f.seek(pos + 26)
            fname_len, extra_len = struct.unpack('<HH', f.read(4))
            f.seek(pos + 30)
            fname = f.read(fname_len).decode('utf-8', errors='replace')

            # 读取压缩大小
            f.seek(pos + 18)
            comp_size = struct.unpack('<I', f.read(4))[0]

            found_files.append({
                'name': fname,
                'offset': pos,
                'comp_size': comp_size,
                'data_offset': pos + 30 + fname_len + extra_len
            })

            # 跳到下一个文件
            next_pos = pos + 30 + fname_len + extra_len + comp_size
            if next_pos <= pos:
                break
            pos = next_pos

        print(f'找到 {len(found_files)} 个文件:')
        for ff in found_files:
            print(f'  {ff["name"]:70s} offset={ff["offset"]:>10d} comp_size={ff["comp_size"]:>10d}')

        # 尝试用 7-Zip 提取
        print(f'\n=== 尝试用 7-Zip 提取 ===')
        import subprocess, shutil
        sevenzip = r'C:\Program Files\7-Zip\7z.exe'
        if not os.path.isfile(sevenzip):
            sevenzip = shutil.which('7z') or '7z'

        extract_dir = 'work/_extract_800177'
        if os.path.exists(extract_dir):
            import shutil as sh
            sh.rmtree(extract_dir)

        result = subprocess.run(
            [sevenzip, 'x', amr_path, f'-o{extract_dir}', '-y'],
            capture_output=True, text=True, timeout=120
        )
        print(f'7-Zip 退出码: {result.returncode}')
        if result.stdout:
            # 只显示最后部分
            lines = result.stdout.strip().split('\n')
            for line in lines[-20:]:
                print(f'  {line}')
        if result.stderr:
            print(f'stderr: {result.stderr[:500]}')

        # 列出提取的文件
        if os.path.isdir(extract_dir):
            extracted = []
            for root, dirs, files in os.walk(extract_dir):
                for fname in files:
                    fpath = os.path.join(root, fname)
                    relpath = os.path.relpath(fpath, extract_dir).replace('\\', '/')
                    extracted.append((relpath, os.path.getsize(fpath)))
            print(f'\n提取了 {len(extracted)} 个文件:')
            for relpath, size in sorted(extracted):
                print(f'  {relpath:70s} {size:>10d}')
