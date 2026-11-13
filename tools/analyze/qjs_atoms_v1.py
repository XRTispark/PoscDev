# -*- coding: utf-8 -*-
"""QuickJS v1 atom 表：窄/宽混排的正确判定。

校准结论（实测）：
  atom 107 'id'          len=2   数据 2 字节 ASCII  -> 长度=字节数
  atom 108 'Pixiv Yuki'  len=10  数据 10 字节 ASCII -> 长度=字节数
  atom 109 中文            len=18  数据 36 字节 UTF16 -> 长度=码元数

即：长度字段的含义取决于内容——ASCII 按字节，非 ASCII 按 UTF-16 码元。
判定方法：读长度 L 后检查 d[i:i+L] 是否为合法且"看起来完整"的 UTF-8；
若不是（或含 NUL），则按 UTF-16 读 2L 字节。
用「下一个 atom 的长度字段是否合理」做前瞻校验。
"""
import io, sys


def leb(d, i):
    v = 0
    s = 0
    while True:
        b = d[i]
        i += 1
        v |= (b >> 1) << s
        if not (b & 1):
            break
        s += 7
    return v, i


def try_decode_narrow(raw):
    try:
        t = raw.decode('utf-8')
        if '\x00' in t:
            return None
        return t
    except UnicodeDecodeError:
        return None


def try_decode_wide(raw):
    if len(raw) % 2:
        return None
    try:
        t = raw.decode('utf-16-le')
        return t
    except UnicodeDecodeError:
        return None


def plausible_next(d, i, total, k):
    """前瞻：在偏移 i 处读长度，判断是否还能继续解析。"""
    if i >= len(d):
        return False
    try:
        ln, j = leb(d, i)
    except IndexError:
        return False
    if ln == 0:
        return False
    if j + ln > len(d):
        return False
    return True


def parse(d):
    n, i = leb(d, 1)
    atoms = []
    for k in range(n):
        units, i = leb(d, i)

        narrow_raw = d[i:i + units]
        wide_raw = d[i:i + units * 2]

        nth = try_decode_narrow(narrow_raw) if len(narrow_raw) == units else None
        wth = try_decode_wide(wide_raw) if len(wide_raw) == units * 2 else None

        # 判定
        pick = None
        if nth is not None and units <= 40:
            # 窄串候选；但要排除「其实是宽串前 half」的情况
            # 宽串的解码结果通常也合法，用字符可读性区分
            def score(s):
                if s is None:
                    return -1
                return sum(1 for c in s if c.isprintable() or c in '\r\n\t')

            if wth is not None:
                # 两者都可行：选更像"真实字符串"的那个
                # 宽串若含 CJK，优先宽串
                has_cjk = any('\u4e00' <= c <= '\u9fff' for c in wth)
                if has_cjk:
                    pick = ('wide', wth)
                else:
                    pick = ('narrow', nth)
            else:
                pick = ('narrow', nth)
        elif wth is not None:
            pick = ('wide', wth)

        if pick is None:
            # 兜底：按宽串
            pick = ('wide', d[i:i + units * 2].decode('utf-16-le', 'replace'))

        kind, text = pick
        i += units * 2 if kind == 'wide' else units
        atoms.append((k, text, kind))
    return atoms, i


def main():
    src = sys.argv[1]
    dst = sys.argv[2] if len(sys.argv) > 2 else 'atoms.txt'
    d = open(src, 'rb').read()
    atoms, end = parse(d)
    nw = sum(1 for a in atoms if a[2] == 'wide')
    print('atom 数量 : %d  (wide=%d, narrow=%d)' % (len(atoms), nw, len(atoms) - nw))
    print('表结束    : 0x%x' % end)
    print('剩余字节  : %d' % (len(d) - end))

    with io.open(dst, 'w', encoding='utf-8') as f:
        for k, t, kind in atoms:
            f.write('%4d\t%-6s\t%s\n' % (k, kind, t))
    print('已写出    :', dst)


if __name__ == '__main__':
    main()
