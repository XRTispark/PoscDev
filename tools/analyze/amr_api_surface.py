# -*- coding: utf-8 -*-
"""两个包的原生库注册表 + JS 侧 require 模块面 对比。"""
import os, io, re, json, zipfile, collections

A = r'C:\Users\34784\Downloads\LoliAPP_rk_4.0.1（支持在线更新）.amr'
B = r'C:\Users\34784\Downloads\loli_v2.1.20_满血版.amr'
OUT = r'E:\A CODING\LoliCVi\work\amr_api_surface.txt'

# 设备上已知的 JSAPI 模块名（JS 侧 require 用）
KNOWN_MODULES = [
    'Spell', 'RimeIme', 'Fetch', 'Dbase', 'Shell', 'Audio', 'Video', 'Image',
    'Http', 'Storage', 'Device', 'Update', 'Ime', 'ScanInput', 'Chunk',
    'bridge', 'Page', 'App', 'Update', 'File', 'Crypto', 'Net',
]


def strings(d, minlen=4):
    return re.findall(rb'[\x20-\x7e]{%d,}' % minlen, d)


def so_modules(d, tag, f):
    """在 .so 的 rodata 里找模块名（NUL 包围的短标识符）。"""
    f.write('\n--- %s 原生库里的模块名候选 ---\n' % tag)
    # 所有 NUL 分隔的纯标识符
    ids = re.findall(rb'(?<=\x00)([A-Za-z][A-Za-z0-9_]{2,20})(?=\x00)', d)
    c = collections.Counter(i.decode() for i in ids)
    hits = [(n, c[n]) for n in KNOWN_MODULES if n in c]
    for n, k in hits:
        f.write('  %-12s x%d\n' % (n, k))
    # 找 __proto / SetProtoMethod 附近的注册块
    for pat in (b'Spell', b'RimeIme', b'register', b'SetProto'):
        n = d.count(pat)
        if n:
            f.write('  "%s" 出现 %d 次\n' % (pat.decode(), n))
    return dict(hits)


def js_modules(z, tag, f):
    """解析每个 js.bin 的原子表，提取 require 的模块名和使用的桥接方法。"""
    f.write('\n--- %s JS 侧 API 面 ---\n' % tag)
    atom_all = collections.Counter()
    mods = collections.Counter()
    for n in z.namelist():
        if not n.endswith('.js.bin'):
            continue
        d = z.read(n)
        # 原子表：从第 2 字节后开始，NUL 分隔的 UTF-8 串，带 1 字节长度前缀
        # 直接粗暴切：把所有可打印 UTF-8 片段取出
        parts = re.split(rb'\x00', d[1:])
        for p in parts:
            if len(p) < 3:
                continue
            try:
                s = p[1:].decode('utf-8')  # 去掉长度前缀字节
            except UnicodeDecodeError:
                continue
            if not s or len(s) > 60:
                continue
            atom_all[s] += 1
            if s in KNOWN_MODULES:
                mods[s] += 1
    f.write('  原子总数 %d，唯一 %d\n' % (sum(atom_all.values()), len(atom_all)))
    f.write('  出现的模块名: %s\n' % ', '.join('%s(%d)' % (k, v) for k, v in mods.most_common()))
    # 桥接方法（用到 bridge.xxx 的）
    bridge_methods = [s for s in atom_all if re.match(r'^[a-z][A-Za-z0-9]{2,24}$', s)]
    f.write('  小写方法名样本 (%d): %s\n' % (len(bridge_methods), ', '.join(sorted(bridge_methods)[:40])))
    return atom_all


def main():
    f = io.open(OUT, 'w', encoding='utf-8')
    atoms = {}
    for tag, path in (('A=4.0.1', A), ('B=2.1.20', B)):
        z = zipfile.ZipFile(path)
        soname = [n for n in z.namelist() if n.endswith('.so')][0]
        d = z.read(soname)
        f.write('\n' + '=' * 70 + '\n%s  %s\n' % (tag, soname))
        f.write('=' * 70)
        so_modules(d, tag, f)
        atoms[tag] = js_modules(z, tag, f)
        z.close()

    f.write('\n' + '=' * 70 + '\nJS 原子集差集\n' + '=' * 70 + '\n')
    a = set(atoms['A=4.0.1'])
    b = set(atoms['B=2.1.20'])
    f.write('共同原子 %d\n' % len(a & b))
    f.write('\n仅 A 有 (%d)，前 60:\n  %s\n' % (len(a - b), ', '.join(sorted(a - b)[:60])))
    f.write('\n仅 B 有 (%d)，前 60:\n  %s\n' % (len(b - a), ', '.join(sorted(b - a)[:60])))
    f.close()
    print('written:', OUT)


if __name__ == '__main__':
    main()
