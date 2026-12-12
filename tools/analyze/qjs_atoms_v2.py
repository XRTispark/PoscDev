# -*- coding: utf-8 -*-
"""QuickJS 定制字节码 atom 表解析器 v2（2026-12-12 重写版）。

格式（已逐字节重编码验证）
--------------------------
    u8        version = 0x01
    <LEB128>  atom_count          # 标准 LEB128
    repeat atom_count 次:
        <LEB128> v
        wide = v & 1              # 显式宽窄位，不用猜
        n    = v >> 1             # 码元数（wide）/ 字节数（窄）
        数据: wide=0 -> n 字节 latin-1
              wide=1 -> n*2 字节 UTF-16LE
              n == 0 -> 空串，不消费字节
    <函数体字节码>

关键点
------
1. **数据位取 `b & 0x7f`，不是 `b >> 1`。** 旧版（v1 及本文件 12-12 之前的版本）
   都用 `b >> 1`，在 v1.4.4 上会把 count 读成 505 而不是 883，在 2.15.6 上读成
   993 / 表尾 11,703（错），正确是 1,858 / 23,079。
2. **宽窄是 v 的最低位，不需要猜内容。** 旧版靠「这段字节是否全可打印 ASCII」
   在 ASCII / UTF-8 / UTF-16LE 之间回溯，遇到内嵌 shell 脚本的中文注释必然错位。

验证
----
解析后按**记录下来的原始 wide 位与 raw bytes** 重新编码，要求与文件前缀逐字节
一致、且 `len(重编码) == 表尾偏移`。全仓 288 个 v1 `.js.bin` 全部通过，
合计 144,488 个 atom。

用法
----
    python tools/analyze/qjs_atoms_v2.py <dir_or_jsbin_or_amr> [--json out.json] [-v]

    python tools/analyze/qjs_atoms_v2.py projects/randompic/index.js.bin
    python tools/analyze/qjs_atoms_v2.py releases/cvi/pstore-glibc-S.amr
    python tools/analyze/qjs_atoms_v2.py .analysis/pstore_1140
"""
import io
import json
import os
import sys
import zipfile


# ---------------------------------------------------------------- LEB128

def leb(d, i):
    """标准 LEB128 解码：数据取低 7 位，续位看 0x80。"""
    v = 0
    s = 0
    while True:
        if i >= len(d):
            raise IndexError('leb 越界 @0x%x' % i)
        b = d[i]
        i += 1
        v |= (b & 0x7F) << s
        if not (b & 0x80):
            return v, i
        s += 7
        if s > 63:
            raise ValueError('leb 过长 @0x%x' % i)


def leb_enc(v):
    """标准 LEB128 编码。"""
    out = bytearray()
    while True:
        b = v & 0x7F
        v >>= 7
        if v:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


# ---------------------------------------------------------------- 解析

def parse_items(d):
    """解析 atom 表，返回 [(text, wide, raw), ...], table_end, count。

    text 是解码后的字符串；wide/raw 用于无损重编码。
    """
    if not d:
        raise ValueError('空文件')
    if d[0] != 0x01:
        raise ValueError('version=0x%02x（不是 v1 字节码）' % d[0])
    count, pos = leb(d, 1)
    items = []
    for k in range(count):
        v, pos = leb(d, pos)
        wide, n = v & 1, v >> 1
        if n == 0:
            items.append(('', 0, b''))
            continue
        need = n * 2 if wide else n
        raw = d[pos:pos + need]
        if len(raw) != need:
            raise ValueError('atom %d 越界（要 %d B，剩 %d B）'
                             % (k, need, len(raw)))
        try:
            text = raw.decode('utf-16-le' if wide else 'latin-1')
        except UnicodeDecodeError as e:
            raise ValueError('atom %d 解码失败：%s' % (k, e))
        items.append((text, wide, raw))
        pos += need
    return items, pos, count


def parse(d):
    """兼容旧接口：返回 (atoms, table_end, status, declared_count)。"""
    try:
        items, end, cnt = parse_items(d)
    except ValueError as e:
        return [], 0, 'FAIL:%s' % e, 0
    return [t for t, _, _ in items], end, 'OK', cnt


def reencode(items):
    """按记录的 wide 位与 raw bytes 重新编码，用于验证。"""
    out = bytearray(b'\x01')
    out += leb_enc(len(items))
    for _, wide, raw in items:
        n = len(raw) // 2 if wide else len(raw)
        out += leb_enc((n << 1) | wide)
        out += raw
    return bytes(out)


# ---------------------------------------------------------------- IO

def iter_members(target):
    """target 可以是 .amr（zip）/ 目录 / 单个 .js.bin。产出 (name, bytes)。"""
    if os.path.isdir(target):
        for f in sorted(os.listdir(target)):
            if f.endswith('.js.bin'):
                p = os.path.join(target, f)
                with open(p, 'rb') as fh:
                    yield f, fh.read()
        return
    if target.endswith('.amr') or zipfile.is_zipfile(target):
        with zipfile.ZipFile(target) as z:
            for n in sorted(z.namelist()):
                if n.endswith('.js.bin'):
                    yield os.path.basename(n), z.read(n)
        return
    with open(target, 'rb') as fh:
        yield os.path.basename(target), fh.read()


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    if not args:
        print(__doc__)
        return 1
    target = args[0]
    verbose = '-v' in sys.argv
    out = None
    if '--json' in sys.argv:
        out = sys.argv[sys.argv.index('--json') + 1]

    all_atoms = {}
    n_ok = n_fail = n_skip = 0
    total_atoms = 0
    bad_roundtrip = []

    for name, d in iter_members(target):
        if not d or d[0] != 0x01:
            n_skip += 1
            if verbose:
                print('%-34s 跳过（首字节 0x%02x，非 v1 字节码）'
                      % (name, d[0] if d else 0))
            continue
        try:
            items, end, cnt = parse_items(d)
        except ValueError as e:
            n_fail += 1
            print('%-34s %8d B  FAIL %s' % (name, len(d), e))
            continue
        atoms = [t for t, _, _ in items]
        rt = reencode(items)
        ok_rt = rt == d[:end]
        if not ok_rt:
            bad_roundtrip.append(name)
        n_ok += 1
        total_atoms += len(atoms)
        all_atoms[name] = atoms
        print('%-34s %8d B  count=%-5d 表尾=0x%-6x body=%-7d 还原=%s'
              % (name, len(d), cnt, end, len(d) - end,
                 'OK' if ok_rt else 'MISMATCH'))

    print('-' * 78)
    print('模块 %d（OK %d / FAIL %d / 跳过 %d）  atom 合计 %d'
          % (n_ok + n_fail + n_skip, n_ok, n_fail, n_skip, total_atoms))
    if bad_roundtrip:
        print('✗ 重编码不一致：%s' % ', '.join(bad_roundtrip))
    elif n_ok:
        print('✓ 全部逐字节还原')

    if out:
        with io.open(out, 'w', encoding='utf-8') as f:
            json.dump(all_atoms, f, ensure_ascii=False, indent=1)
        print('写入 %s（%d 个模块）' % (out, len(all_atoms)))
    return 0 if (n_fail == 0 and not bad_roundtrip) else 2


if __name__ == '__main__':
    sys.exit(main())
