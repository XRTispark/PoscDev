# -*- coding: utf-8 -*-
"""提取 loli bridge 库中各模块暴露给 JS 的方法名。

JQuick 的 SetProtoMethod("name", fn) 会把方法名作为独立 NUL 串留在 .rodata。
策略：在模块注册日志附近与常见方法名白名单做交叉验证，
     并扫描整个 .rodata 找形如 readFile/writeFile/listDir 这类命名。
"""
import io, re

SO = r'E:\A CODING\LoliCVi\work\loli_ref\libjsapi_bridge.so'
OUT = r'E:\A CODING\LoliCVi\work\loli_bridge_methods.txt'

# 文件操作相关候选名（含常见拼写变体）
CANDS = [
    # 读
    'readFile', 'read', 'readText', 'readBinary', 'openFile', 'loadFile',
    'readDir', 'readdir', 'listDir', 'listFiles', 'list', 'scanDir',
    'stat', 'statFile', 'fileSize', 'size', 'exists', 'fileExists', 'isFile', 'isDir',
    # 写
    'writeFile', 'write', 'writeText', 'writeBinary', 'saveFile', 'save',
    'appendFile', 'append', 'createFile', 'touch',
    # 目录
    'mkdir', 'mkDir', 'makeDir', 'mkdirs', 'ensureDir', 'rmdir', 'removeDir',
    # 删除/移动
    'unlink', 'remove', 'rm', 'delete', 'del', 'rename', 'move', 'mv', 'copy', 'cp',
    # 执行
    'exec', 'execShell', 'shell', 'run', 'system', 'popen', 'spawn',
    # 其他
    'getInfo', 'getPath', 'getSize', 'checksum', 'md5',
    # shell 模块
    'openPty', 'write', 'resize', 'close', 'readLoop',
]


def main():
    d = open(SO, 'rb').read()
    f = io.open(OUT, 'w', encoding='utf-8')
    f.write('文件 %d B\n\n' % len(d))

    found = {}
    for name in CANDS:
        # 精确匹配 NUL 包围
        pat = re.compile(rb'(?<=\x00)' + re.escape(name.encode()) + rb'(?=\x00)')
        ms = list(pat.finditer(d))
        if ms:
            found[name] = [m.start() for m in ms]

    f.write('=== 命中的方法名（NUL 包围，精确匹配）===\n')
    for name in CANDS:
        if name in found:
            offs = ', '.join('0x%x' % o for o in found[name][:4])
            f.write('  %-16s %d 处  %s\n' % (name, len(found[name]), offs))

    f.write('\n=== 未命中 ===\n')
    f.write('  ' + ' '.join(n for n in CANDS if n not in found) + '\n\n')

    # 在 Files 注册日志附近 512 字节内找可读串
    i = d.find(b'[bridge] Files')
    if i > 0:
        f.write('=== [bridge] Files 附近 600 字节的可读串 ===\n')
        seg = d[max(0, i - 300):i + 300]
        for m in re.finditer(rb'[ -~]{3,40}', seg):
            f.write('  %s\n' % m.group(0).decode('ascii', 'replace'))

    f.close()
    print('written', OUT)


if __name__ == '__main__':
    main()
