# -*- coding: utf-8 -*-
"""把设备 /dev/fb0 原始帧缓冲转成 PNG（32bpp BGRA，支持旋转）。"""
import struct, zlib, sys, os

W, H, STRIDE = 172, 1120, 688


def chunk(t, d):
    return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)


def fb_to_png(raw_path, out_path, rotate=0):
    raw = open(raw_path, 'rb').read()
    need = STRIDE * H
    if len(raw) < need:
        raw = raw.ljust(need, b'\0')

    # 取出像素矩阵 BGRA
    pix = []
    for y in range(H):
        off = y * STRIDE
        row = []
        for x in range(W):
            b, g, r, a = raw[off + x * 4: off + x * 4 + 4]
            row.append((r, g, b))
        pix.append(row)

    if rotate == 90:
        # 顺时针 90
        pix = [[pix[H - 1 - y][x] for y in range(H)] for x in range(W)]
    elif rotate == 270:
        pix = [[pix[y][W - 1 - x] for y in range(H)] for x in range(W)]

    h = len(pix)
    w = len(pix[0])
    rows = [b'\x00' + b''.join(bytes(p) for p in row) for row in pix]

    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(b''.join(rows), 9))
    png += chunk(b'IEND', b'')
    open(out_path, 'wb').write(png)
    print('written %s  %dx%d  %d B' % (out_path, w, h, len(png)))


if __name__ == '__main__':
    src = sys.argv[1]
    dst = sys.argv[2]
    rot = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    fb_to_png(src, dst, rot)
