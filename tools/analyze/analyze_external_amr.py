# -*- coding: utf-8 -*-
"""分析两个外部 amr 包：结构 / manifest / 原生库 / JS 字节码 / 与基线对比。"""
import os, sys, io, json, zipfile, hashlib, struct, re

TARGETS = [
    r'C:\Users\34784\Downloads\LoliAPP_rk_4.0.1（支持在线更新）.amr',
    r'C:\Users\34784\Downloads\loli_v2.1.20_满血版.amr',
]
OUT = r'E:\A CODING\LoliCVi\work\amr_diff_analysis.txt'

# 已知基线（仓库里已有的 CVI 包，用于对照）
BASELINE = r'E:\A CODING\LoliCVi\releases\cvi\loli_v2.0.41_cvi_imefix.amr'

KNOWN_SO = {
    '0bc8ebefa1202e48df374217995d1a12': 'CVI 9.4MB 原版（模块名 RimeIme）',
    '55c1e593fa371ee4735d10facb917c56': 'CVI 9.4MB 修复版（模块名 Spell）',
    'e74a52adddc1': 'CVI 2.22MB 精简版',
}


def elf_info(d):
    if d[:4] != b'\x7fELF':
        return None
    cls = '32-bit' if d[4] == 1 else '64-bit'
    endian = 'LE' if d[5] == 1 else 'BE'
    mach = struct.unpack('<H', d[18:20])[0]
    names = {40: 'ARM', 183: 'AArch64', 3: 'x86', 62: 'x86-64'}
    return '%s %s %s' % (cls, endian, names.get(mach, 'mach=%d' % mach))


PY_TAG = re.compile(rb'\b(RimeIme|Spell|AudioBridge|ChatyBridge|HttpServerBridge|'
                    rb'FilesBridge|FetchBridge|ShellBridge|VideoBridge|'
                    rb'ImeBridge|UpdateBridge|DeviceIdentity)\b')

# 已知的模块名 -> 是否为 JQuick 注册表条目
REG_TAIL = re.compile(rb'(start|getStatus|createSession|initialize|getCandidates)\x00')


def scan_registry(d):
    """扫描 .rodata 里 NUL 分隔、后跟方法名的模块注册表条目。"""
    hits = []
    for m in re.finditer(rb'[A-Za-z][A-Za-z0-9_]{2,24}\x00', d):
        p = m.start()
        name = m.group(0)[:-1]
        tail = d[p + len(m.group(0)): p + len(m.group(0)) + 60]
        if REG_TAIL.match(tail):
            hits.append((name.decode('ascii', 'replace'), p))
    return hits


def bc_probe(d):
    """探测 *.js.bin 是 v1 原子表还是旧格式。"""
    if not d:
        return 'empty'
    head = d[:8]
    # v1: 首字节 0x01，第二字节起为长度，然后是 NUL 分隔的原子表
    if head[0] == 0x01:
        # 尝试解析原子表
        try:
            i = 1
            # 读 varint
            val = 0; shift = 0
            while i < len(d):
                b = d[i]; i += 1
                val |= (b & 0x7f) << shift
                if not (b & 0x80):
                    break
                shift += 7
            atoms = []
            j = i
            for _ in range(6):
                e = d.find(b'\x00', j)
                if e < 0:
                    break
                atoms.append(d[j:e].decode('utf-8', 'replace'))
                j = e + 1
            return 'v1-bytecode (len=0x%x) atoms=%s' % (val, atoms[:5])
        except Exception as e:
            return 'v1-bytecode (parse fail: %s)' % e
    return 'unknown head=%s' % head.hex()


def analyze(path, f):
    f.write('\n' + '=' * 78 + '\n')
    f.write('文件: %s\n' % os.path.basename(path))
    f.write('=' * 78 + '\n')

    if not os.path.exists(path):
        f.write('!! 文件不存在\n')
        return None

    size = os.path.getsize(path)
    f.write('大小: %d B (%.2f MB)\n' % (size, size / 1024 / 1024))

    # --- ZIP 完整性 ---
    try:
        z = zipfile.ZipFile(path)
        names = z.namelist()
        bad = z.testzip()
        f.write('ZIP: 可打开，条目 %d，CRC %s\n' % (len(names), '全部通过' if bad is None else '损坏: ' + bad))
    except zipfile.BadZipFile as e:
        f.write('ZIP: 损坏/截断 -> %s\n' % e)
        # 尝试找 EOCD
        with open(path, 'rb') as fh:
            fh.seek(max(0, size - 65536))
            tail = fh.read()
        f.write('  EOCD 存在: %s\n' % (tail.rfind(b'PK\x05\x06') >= 0))
        return None

    info = {'path': path, 'size': size, 'entries': len(names)}

    # --- manifest ---
    if 'manifest.json' in names:
        raw = z.read('manifest.json')
        f.write('manifest BOM: %s\n' % (raw[:3] == b'\xef\xbb\xbf'))
        m = json.loads(raw.decode('utf-8-sig'))
        info['manifest'] = m
        for k in ('appName', 'appid', 'version', 'icon'):
            f.write('  %-9s %s\n' % (k + ':', m.get(k)))
        qj = m.get('quickjs') or {}
        f.write('  quickjs:  %s\n' % json.dumps(qj, ensure_ascii=False))
        cert = m.get('cert') or {}
        f.write('  cert:    %d 项\n' % len(cert))
        f.write('  top keys: %s\n' % ', '.join(sorted(m.keys())))

        # cert 与实际比对
        miss, badsize, badmd5 = [], [], []
        for fn, c in cert.items():
            if fn not in names:
                miss.append(fn); continue
            d = z.read(fn)
            if len(d) != c.get('size'):
                badsize.append(fn)
            elif hashlib.md5(d).hexdigest() != c.get('md5'):
                badmd5.append(fn)
        f.write('  校验: 缺失 %d, 大小不符 %d, md5 不符 %d\n' % (len(miss), len(badsize), len(badmd5)))
        if miss[:5]:   f.write('    缺失示例: %s\n' % miss[:5])
        if badsize[:5]: f.write('    大小不符: %s\n' % badsize[:5])
        if badmd5[:5]:  f.write('    md5不符: %s\n' % badmd5[:5])

        # 未在 cert 中的条目
        extra = [n for n in names if n not in cert and not n.endswith('/')]
        if extra:
            f.write('  未记录在 cert 的条目 (%d): %s\n' % (len(extra), extra[:6]))
    else:
        f.write('!! 无 manifest.json\n')

    # --- 原生库 ---
    so_list = [n for n in names if n.endswith('.so') or '.so.' in n]
    f.write('\n--- 原生库 (%d) ---\n' % len(so_list))
    info['so'] = []
    for n in so_list:
        d = z.read(n)
        md5 = hashlib.md5(d).hexdigest()
        ei = elf_info(d)
        f.write('  %s\n' % n)
        f.write('    %d B (%.2f MB)  md5=%s\n' % (len(d), len(d) / 1024 / 1024, md5))
        f.write('    ELF: %s\n' % (ei or '非 ELF'))
        note = KNOWN_SO.get(md5[:12]) or KNOWN_SO.get(md5)
        if note:
            f.write('    识别: %s\n' % note)
        info['so'].append((n, len(d), md5, ei))

        # 模块注册表
        reg = scan_registry(d)
        if reg:
            f.write('    模块注册表 (%d): %s\n' % (len(reg), ', '.join(x[0] for x in reg)))
        tags = sorted(set(m.group(0).decode() for m in PY_TAG.finditer(d)))
        if tags:
            f.write('    桥接符号: %s\n' % ', '.join(tags))

    # --- JS 字节码 ---
    jsbins = [n for n in names if n.endswith('.js.bin')]
    f.write('\n--- JS 字节码 (%d) ---\n' % len(jsbins))
    info['js'] = []
    for n in sorted(jsbins):
        d = z.read(n)
        f.write('  %-34s %8d B  %s\n' % (n, len(d), bc_probe(d)))
        info['js'].append((n, len(d)))

    # --- 其他资源 ---
    other = [n for n in names if not n.endswith(('.js.bin', '.so', '.so.1', '.so.2'))
             and not n.endswith('.so') and n != 'manifest.json' and not n.endswith('/')]
    f.write('\n--- 其他文件 (%d) ---\n' % len(other))
    for n in other[:25]:
        f.write('  %-52s %9d B\n' % (n, z.infolist()[names.index(n)].file_size))
    if len(other) > 25:
        f.write('  ... 另有 %d 项\n' % (len(other) - 25))

    z.close()
    return info


def main():
    f = io.open(OUT, 'w', encoding='utf-8')
    f.write('AMR 包分析\n生成时间: 见文件时间\n')
    results = []
    for p in TARGETS:
        results.append(analyze(p, f))

    # --- 对比 ---
    f.write('\n' + '=' * 78 + '\n')
    f.write('两个包横向对比\n')
    f.write('=' * 78 + '\n')
    a, b = results[0], results[1]
    if a and b:
        rows = [
            ('大小 (MB)', '%.2f' % (a['size'] / 1048576), '%.2f' % (b['size'] / 1048576)),
            ('条目数', str(a['entries']), str(b['entries'])),
            ('appid', (a.get('manifest') or {}).get('appid', '-'), (b.get('manifest') or {}).get('appid', '-')),
            ('version', (a.get('manifest') or {}).get('version', '-'), (b.get('manifest') or {}).get('version', '-')),
            ('appName', (a.get('manifest') or {}).get('appName', '-'), (b.get('manifest') or {}).get('appName', '-')),
            ('cert 项', str(len(((a.get('manifest') or {}).get('cert') or {}))), str(len(((b.get('manifest') or {}).get('cert') or {})))),
            ('原生库数', str(len(a['so'])), str(len(b['so']))),
            ('JS 字节码数', str(len(a['js'])), str(len(b['js']))),
        ]
        f.write('%-14s | %-32s | %-32s\n' % ('项目', 'LoliAPP_rk_4.0.1', 'loli_v2.1.20_满血版'))
        f.write('-' * 84 + '\n')
        for k, x, y in rows:
            f.write('%-14s | %-32s | %-32s\n' % (k, x, y))

        # .so 对比
        f.write('\n原生库对比:\n')
        for tag, r in (('A', a), ('B', b)):
            for n, sz, md5, ei in r['so']:
                f.write('  %s  %-30s %9d B  %-22s %s\n' % (tag, n, sz, ei or '-', md5[:16]))

        # 字节码模块名对比
        f.write('\nJS 字节码清单对比（模块名）:\n')
        na = {n for n, _ in a['js']}
        nb = {n for n, _ in b['js']}
        f.write('  仅 A 有 (%d): %s\n' % (len(na - nb), sorted(na - nb)[:10]))
        f.write('  仅 B 有 (%d): %s\n' % (len(nb - na), sorted(nb - na)[:10]))
        f.write('  共同 (%d)\n' % len(na & nb))

    f.close()
    print('written:', OUT)


if __name__ == '__main__':
    main()
