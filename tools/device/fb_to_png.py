# -*- coding: utf-8 -*-
"""按设备真实可见分辨率重画 framebuffer。

fb0: xres=170 yres=560, bpp=32, line_length=688
     红(16,8) 绿(8,8) 蓝(0,8)  -> BGRA
     实际 R 在 bit16 起，即小端内存序为 B,G,R,A
"""
import struct, zlib, sys

W, H, STRIDE = 170, 560, 688


def chunk(t, d):
    return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)


def main():
    raw = open(sys.argv[1], 'rb').read()
    out_path = sys.argv[2]
    rot = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    need = STRIDE * H
    if len(raw) < need:
        print('警告: 数据不足 %d < %d' % (len(raw), need))
        raw = raw.ljust(need, b'\0')

    pix = []
    for y in range(H):
        off = y * STRIDE
        row = []
        for x in range(W):
            b, g, r, a = raw[off + x * 4: off + x * 4 + 4]
            row.append((r, g, b))
        pix.append(row)

    if rot == 90:
        pix = [[pix[H - 1 - y][x] for y in range(H)] for x in range(W)]
    elif rot == 270:
        pix = [[pix[y][W - 1 - x] for y in range(H)] for x in range(W)]

    h, w = len(pix), len(pix[0])
    rows = [b'\x00' + b''.join(bytes(p) for p in row) for row in pix]
    png = b'\x89PNG\r\n\x1a\n'
    png += chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(b''.join(rows), 9))
    png += chunk(b'IEND', b'')
    open(out_path, 'wb').write(png)

    nz = sum(1 for b in raw[:need] if b)
    print('written %s  %dx%d  %d B   非零像素字节 %.1f%%' % (
        out_path, w, h, len(png), nz * 100.0 / need))


if __name__ == '__main__':
    main()
