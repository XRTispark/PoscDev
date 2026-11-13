# -*- coding: utf-8 -*-
"""从 qjsc 生成的 .c 文件提取字节码二进制。"""
import re
import sys


def main():
    src = sys.argv[1]
    dst = sys.argv[2]
    t = open(src, encoding='utf-8', errors='replace').read()

    # 匹配 const uint8_t NAME[len] = { ... };
    m = re.search(r'const uint8_t\s+\w+\[\d+\]\s*=\s*\{(.*?)\};', t, re.S)
    if not m:
        print('未找到字节数组')
        return 1

    body = m.group(1)
    vals = [int(x, 16) for x in re.findall(r'0x([0-9a-fA-F]{2})', body)]
    data = bytes(vals)
    open(dst, 'wb').write(data)

    print('提取 %d 字节 -> %s' % (len(data), dst))
    print('前 32 字节: %s' % data[:32].hex(' '))
    print('version = 0x%02x' % data[0])
    return 0


if __name__ == '__main__':
    sys.exit(main())
