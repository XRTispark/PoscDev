# -*- coding: utf-8 -*-
"""v1 字节码 atom 表解析器 —— 最终版。

已确证的关键事实（来自 rp144 的 0x1df 处）：
    atom 108 'Pixiv Yuki'  0x1d4 len=0x14(lowbit 10) 数据 0x1d5..0x1df
    atom 109 中文            0x1df len=0x25(lowbit 18) 数据 0x1e0..0x204 (18码元=36字节)
    0x204 = 0x08 是 atom110 'desc' 的 len  ← 完美对齐

因此：
  - len 字段用 **lowbit 编码**（(b>>1) 累加）
  - 「续位」判定：只有当 (b>>1) < 0x40 且后续字节属于数据时才停
  - 数据长度：窄串 = len 字节；宽串 = len*2 字节

实用的判定顺序（对每个 atom）：
  1. 用 lowbit 单字节读 len0 = b>>1
  2. 若 b&1==1（看似续位），也先按单字节 len0 尝试：
       a) 若 d[pos:pos+len0] 全 ASCII -> 窄串，消费 len0
       b) 否则若 pos+len0*2 内 UTF-16 可解且下一个 len 合理 -> 宽串
  3. 都不成立才按多字节 leb 继续
"""
import io
import sys


def read_len(d, i, prefer_single=True):
    """返回 (len_value, next_pos, is_wide_guess)"""
    b = d[i]
    v0 = b >> 1
    cont = bool(b & 1)

    if not cont:
        return v0, i + 1

    # 看似续位：先按单字节试探
    if prefer_single:
        # 窄串候选
        if i + 1 + v0 <= len(d):
            seg = d[i + 1:i + 1 + v0]
            if seg and all(0x20 <= x < 0x7f or x in (9, 10, 13) for x in seg):
                return v0, i + 1
        # 宽串候选
        if i + 1 + v0 * 2 <= len(d):
            seg = d[i + 1:i + 1 + v0 * 2]
            try:
                seg.decode('utf-16-le')
                # 检查下一个 len 位置是否合理
                nxt = i + 1 + v0 * 2
                return v0, i + 1
            except UnicodeDecodeError:
                pass

    # 多字节 leb
    val = 0
    s = 0
    j = i
    while True:
        bb = d[j]
        j += 1
        val |= (bb >> 1) << s
        if not (bb & 1):
            break
        s += 7
    return val, j


def parse(d):
    assert d[0] == 0x01
    b = d[1]
    # atom_count 同样用 lowbit
    cnt = 0
    s = 0
    j = 1
    while True:
        bb = d[j]
        j += 1
        cnt |= (bb >> 1) << s
        if not (bb & 1):
            break
        s += 7
    # rp144: 0xf3 0x06 -> 505；s1395: 0x30 -> 24
    pos = j
    atoms = []
    for k in range(cnt):
        st = pos
        try:
            ln, pos = read_len(d, pos)
        except IndexError:
            return atoms, st, 'len越界'
        if ln <= 0:
            return atoms, st, 'len=%d' % ln

        narrow = d[pos:pos + ln]
        wide = d[pos:pos + ln * 2]

        is_narrow = bool(narrow) and all(
            0x20 <= x < 0x7f or x in (9, 10, 13) for x in narrow)

        if is_narrow:
            atoms.append(narrow.decode('ascii'))
            pos += ln
        else:
            if len(wide) < ln * 2:
                return atoms, st, '宽数据不足'
            try:
                atoms.append(wide.decode('utf-16-le'))
            except UnicodeDecodeError:
                return atoms, st, '宽解码失败'
            pos += ln * 2
    return atoms, pos, 'OK'


def main():
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else None
    d = open(src, 'rb').read()
    atoms, end, status = parse(d)
    print('%s' % src)
    print('  文件 %d B  实得 %d 个 atom  状态=%s  表结束 0x%x  函数体 %d B'
          % (len(d), len(atoms), status, end, len(d) - end))
    if atoms:
        print('  前 6: %r' % atoms[:6])
        print('  后 4: %r' % atoms[-4:])
    if dst:
        with io.open(dst, 'w', encoding='utf-8') as f:
            for k, t in enumerate(atoms):
                f.write('%4d\t%s\n' % (k, t))


if __name__ == '__main__':
    main()
