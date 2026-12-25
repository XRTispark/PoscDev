# -*- coding: utf-8 -*-
"""証呔APP 3.4.0（arm64）深度移植可行性 — 静态分析器（只读，不改包）。

用法：
    python3 tools/analyze/zhengchi_deep_port.py <源 .amr> [--json 输出路径]

产出：
    work/zhengchi_deep/analysis.json   机器可读结果
    终端摘要                            供报告引用的数字

做什么：
    1. 解析 94 个 .js.bin 的 QuickJS v1 atom 表（标准 LEB128 + wide 位）
    2. 模块矩阵：15 个候选模块在多少 bundle 里出现，CVI 库是否具备
    3. API 差集：atom ∩ 証呔 bridge 字符串表 − CVI 库字符串，按 bundle 统计
    4. 端点清单：从 .js.bin / .so 抽 URL，按域名聚合
    5. 原生资产清单：包内 .so 与 offline-ocr.tar.gz 内 ELF 的架构/依赖/大小
"""
import hashlib
import io
import json
import os
import re
import struct
import sys
import tarfile
import zipfile
from collections import Counter, defaultdict

DEFAULT_CVI = '/workspace/libs/installed_cvi_spell.so'
DEFAULT_OUT = '/workspace/work/zhengchi_deep/analysis.json'

MODULES = [
    'bridge', 'Spell', 'RimeIme', 'Camera', 'Chaty', 'McFast',
    'account_http', 'pstore_license', 'Datas', 'Files', 'Shell',
    'Fetch', 'Video', 'Audio', 'fs',
]

# CVI 库「有没有」的判定：Bridge 类名（_ZTI/...）或注册名字符串
CVI_MARKERS = {
    'bridge': ['ShellBridge', 'FilesBridge'],
    'Spell': ['SpellBridge'],          # CVI 只有 RimeImeBridge，无 SpellBridge
    'RimeIme': ['RimeImeBridge'],
    'Camera': ['CameraBridge'],
    'Chaty': ['ChatyBridge'],
    'McFast': ['McFastBridge'],
    'account_http': ['account_http'],
    'pstore_license': ['pstore_license'],
    'Datas': ['DatasBridge'],
    'Files': ['FilesBridge'],
    'Shell': ['ShellBridge'],
    'Fetch': ['FetchBridge'],
    'Video': ['VideoBridge'],
    'Audio': ['AudioBridge'],
    'fs': ['[fs]', 'fsBridge'],
}

METHOD_RE = re.compile(
    r'^(get|set|open|close|start|stop|read|write|list|load|save|play|pause|'
    r'show|hide|is|has|send|recv|request|fetch|upload|download|install|remove|'
    r'delete|create|query|check|apply|clear|update|register|login|logout|'
    r'screenshot|recognize|capture|preview|scan|ocr|dump)[A-Z]'
)


# ---------------- QuickJS v1 atom 表 ----------------

def leb128(d, i):
    v = 0
    shift = 0
    while True:
        b = d[i]
        i += 1
        v |= (b & 0x7f) << shift
        if not (b & 0x80):
            return v, i
        shift += 7
        if shift > 35:
            raise ValueError('leb128 too long at %#x' % i)


def parse_atoms(d):
    if not d or d[0] != 0x01:
        raise ValueError('tag != 0x01: %r' % (d[:1],))
    n, i = leb128(d, 1)
    atoms = []
    for _ in range(n):
        v, i = leb128(d, i)
        wide = v & 1
        nchars = v >> 1
        blen = nchars * 2 if wide else nchars
        raw = d[i:i + blen]
        i += blen
        if wide:
            atoms.append(raw.decode('utf-16-le', 'replace'))
        else:
            atoms.append(raw.decode('utf-8', 'replace'))
    return atoms


# ---------------- ELF 最小解析 ----------------

def elf_info(data):
    """返回 {class, machine, needed}；非 ELF 返回 None。"""
    if len(data) < 64 or data[:4] != b'\x7fELF':
        return None
    cls = data[4]            # 1=32bit 2=64bit
    endian = '<' if data[5] == 1 else '>'
    machine = struct.unpack_from(endian + 'H', data, 18)[0]
    try:
        if cls == 2:
            shoff = struct.unpack_from(endian + 'Q', data, 0x28)[0]
            shentsize = struct.unpack_from(endian + 'H', data, 0x3a)[0]
            shnum = struct.unpack_from(endian + 'H', data, 0x3c)[0]
            shstrndx = struct.unpack_from(endian + 'H', data, 0x3e)[0]
            fmt = endian + 'IIQQQQIIQQ'
        else:
            shoff = struct.unpack_from(endian + 'I', data, 0x20)[0]
            shentsize = struct.unpack_from(endian + 'H', data, 0x2e)[0]
            shnum = struct.unpack_from(endian + 'H', data, 0x30)[0]
            shstrndx = struct.unpack_from(endian + 'H', data, 0x32)[0]
            fmt = endian + 'IIIIIIIIII'
        secs = []
        for k in range(shnum):
            off = shoff + k * shentsize
            vals = struct.unpack_from(fmt, data, off)
            if cls == 2:
                name, typ, flags, addr, offset, size, link, info, align, entsize = vals
            else:
                name, typ, flags, addr, offset, size, link, info, align, entsize = vals
            secs.append(dict(name=name, typ=typ, off=offset, size=size,
                             link=link, entsize=entsize))
        if shstrndx >= len(secs):
            return dict(cls=cls, machine=machine, needed=[])
        s = secs[shstrndx]
        shstr = data[s['off']:s['off'] + s['size']]
        for sec in secs:
            e = shstr.find(b'\0', sec['name'])
            sec['sname'] = shstr[sec['name']:e].decode('latin-1')
        by = {sec['sname']: sec for sec in secs}
        needed = []
        if '.dynamic' in by and '.dynstr' in by:
            ds = by['.dynstr']
            dynstr = data[ds['off']:ds['off'] + ds['size']]
            d = by['.dynamic']
            entsize = d['entsize'] or (16 if cls == 2 else 8)
            fmt2 = endian + ('qQ' if cls == 2 else 'iI')
            for o in range(d['off'], d['off'] + d['size'], entsize):
                tag, val = struct.unpack_from(fmt2, data, o)
                if tag == 0:
                    break
                if tag == 1:  # DT_NEEDED
                    e = dynstr.find(b'\0', val)
                    needed.append(dynstr[val:e].decode('latin-1'))
        return dict(cls=cls, machine=machine, needed=needed)
    except Exception:
        return dict(cls=cls, machine=machine, needed=[])


MACHINE_NAMES = {40: 'ARM', 183: 'AArch64', 62: 'x86-64', 3: 'x86'}


def arch_name(info):
    if not info:
        return 'not-elf'
    m = MACHINE_NAMES.get(info['machine'], str(info['machine']))
    return '%s %d-bit' % (m, 32 if info['cls'] == 1 else 64)


# ---------------- 字符串提取 ----------------

def cstrings(data, minlen=3, maxlen=80):
    return set(
        s.decode('ascii', 'ignore')
        for s in re.split(rb'\x00+', data)
        if minlen <= len(s) <= maxlen and all(32 <= c < 127 for c in s)
    )


def bridge_classes(data):
    """从 _ZTI/_ZTV 符号精确取 Bridge 类名（排除 mangled 片段）。"""
    out = set()
    for m in re.finditer(rb'_ZT[IV](\d+)([A-Za-z0-9_]+)', data):
        n = int(m.group(1))
        name = m.group(2)[:n].decode('latin-1')
        if name.endswith('Bridge') and not name.startswith('_'):
            out.add(name)
    return sorted(out)


def domains(urls):
    out = defaultdict(list)
    for u in sorted(urls):
        m = re.match(r'https?://([^/:?#]+)', u)
        if not m:
            continue
        host = m.group(1).lower()
        if not re.match(r'^([a-z0-9][a-z0-9.-]*\.[a-z]{2,}|\d+\.\d+\.\d+\.\d+|localhost)$', host):
            continue
        out[host].append(u)
    return out


# ---------------- 主流程 ----------------

def analyze(amr_path, cvi_path):
    res = {'source': os.path.abspath(amr_path),
           'cvi_lib': os.path.abspath(cvi_path)}

    z = zipfile.ZipFile(amr_path)
    names = z.namelist()
    res['package'] = {
        'entries': len(names),
        'bytes': os.path.getsize(amr_path),
        'md5': hashlib.md5(open(amr_path, 'rb').read()).hexdigest(),
    }
    manifest = json.loads(z.read('manifest.json').decode('utf-8-sig'))
    res['manifest'] = {
        'appid': manifest.get('appid'),
        'appName': manifest.get('appName'),
        'version': manifest.get('version'),
        'keys': sorted(manifest.keys()),
        'cert_count': len(manifest.get('cert', {})),
        'has_props': 'props' in manifest,
    }

    # ---- 1. atom 解析 ----
    bundles = [n for n in names if n.endswith('.js.bin')]
    atoms_by_bundle = {}
    atom_total = 0
    for b in bundles:
        try:
            ats = parse_atoms(z.read(b))
        except Exception as e:
            print('  !! %s: %s' % (b, e))
            continue
        atoms_by_bundle[b] = ats
        atom_total += len(ats)
    res['atoms'] = {
        'bundles': len(bundles),
        'parsed': len(atoms_by_bundle),
        'total': atom_total,
        'empty_bundles': [b for b, a in atoms_by_bundle.items() if not a],
    }

    # ---- 2. 模块矩阵 ----
    app_so = z.read('libs/libjsapi_bridge.so')
    cvi_so = open(cvi_path, 'rb').read()
    app_str = cstrings(app_so)
    cvi_str = cstrings(cvi_so)
    cvi_classes = bridge_classes(cvi_so)
    app_classes = bridge_classes(app_so)

    mod_matrix = {}
    for m in MODULES:
        hits = [b for b, ats in atoms_by_bundle.items() if m in set(ats)]
        markers = CVI_MARKERS[m]
        cvi_has = any(mk.encode() in cvi_so for mk in markers)
        mod_matrix[m] = {
            'bundles': len(hits),
            'bundle_names': sorted(hits)[:6],
            'app_bridge_has': any(mk.encode() in app_so for mk in markers),
            'cvi_has': cvi_has,
            'cvi_marker': markers,
        }
    res['module_matrix'] = mod_matrix
    res['bridge_classes'] = {'app': app_classes, 'cvi': cvi_classes}
    res['bridge_class_diff'] = {
        'only_app': sorted(set(app_classes) - set(cvi_classes)),
        'only_cvi': sorted(set(cvi_classes) - set(app_classes)),
        'shared': sorted(set(app_classes) & set(cvi_classes)),
    }
    # app bridge 有类、但 JS atom 里完全没出现的模块（死模块）
    class_atom_hits = {}
    for c in res['bridge_class_diff']['only_app']:
        base = c[:-len('Bridge')].lower()
        class_atom_hits[c] = sum(
            1 for b, ats in atoms_by_bundle.items()
            if any(base in a.lower() for a in ats)
        )
    res['bridge_class_usage'] = class_atom_hits
    res['unused_bridge_classes'] = {
        c: n for c, n in class_atom_hits.items() if n == 0
    }
    # 应用自带的自描述字符串（说明模块边界）
    evidence = []
    seen = set()
    for b, ats in atoms_by_bundle.items():
        for x in ats:
            if ('jsapi/src' in x or 'shota-offline' in x
                    or 'dictpen-fw' in x) and len(x) > 20 and x not in seen:
                seen.add(x)
                evidence.append({'bundle': b, 'text': x[:220]})
    res['evidence_strings'] = evidence

    # ---- 3. API 差集 ----
    lost_by_bundle = {}
    lost_counter = Counter()
    lost_where = defaultdict(set)
    for b, ats in atoms_by_bundle.items():
        a = set(ats)
        hit = (a & app_str) - cvi_str
        # 过滤明显不是标识符的
        ident = sorted(
            x for x in hit
            if 4 <= len(x) <= 48 and re.match(r'^[A-Za-z_$][A-Za-z0-9_$]+$', x)
        )
        lost_by_bundle[b] = ident
        for x in ident:
            lost_counter[x] += 1
            lost_where[x].add(b)

    res['api_diff'] = {
        'unique_lost_identifiers': len(lost_counter),
        'method_like': sorted(
            [x for x in lost_counter if METHOD_RE.match(x)],
            key=lambda x: (-lost_counter[x], x),
        )[:80],
        'top_bundles': [
            {'bundle': b, 'lost': len(v), 'sample': v[:10]}
            for b, v in sorted(lost_by_bundle.items(),
                               key=lambda kv: -len(kv[1]))[:12]
        ],
    }

    # ---- 4. 端点清单 ----
    urls = set()
    for n in names:
        if not (n.endswith('.js.bin') or n.endswith('.so')):
            continue
        d = z.read(n)
        for m in re.finditer(rb'https?://[\x21-\x7e]{6,120}', d):
            urls.add(m.group().decode('ascii', 'ignore'))
    dom = domains(urls)
    res['endpoints'] = {
        'total_urls': len(urls),
        'domains': {
            k: {'count': len(v), 'sample': v[:4]}
            for k, v in sorted(dom.items(), key=lambda kv: -len(kv[1]))
        },
    }

    # ---- 5. 原生资产清单 ----
    native = []

    def add_native(container, name, size, data):
        info = elf_info(data)
        if not info:
            return
        native.append({
            'container': container,
            'name': name,
            'size': size,
            'arch': arch_name(info),
            'needed': info['needed'],
        })

    for n in names:
        if n.endswith('.so') or n.endswith('.bin'):
            d = z.read(n)
            if d[:4] == b'\x7fELF':
                add_native('package', n, len(d), d)

    ocr = None
    if 'assets/offline-ocr.tar.gz' in names:
        data = z.read('assets/offline-ocr.tar.gz')
        tf = tarfile.open(fileobj=io.BytesIO(data), mode='r:gz')
        members = tf.getmembers()
        elf_members = []
        for m in members:
            if m.isfile():
                head = tf.extractfile(m).read(64)
                if head[:4] == b'\x7fELF':
                    elf_members.append((m.name, m.size, head))
        ocr = {
            'archive_bytes': len(data),
            'members': len(members),
            'uncompressed_bytes': sum(m.size for m in members),
            'elf_count': len(elf_members),
            'elf_arch': sorted(set(
                arch_name(elf_info(tf.extractfile(n).read()))
                for n, _, _ in elf_members
            )),
            'binaries': [n for n, _, _ in elf_members if '/bin/' in n],
            'models': [n for n, s, _ in
                       [(m.name, m.size, None) for m in members]
                       if n.endswith('.traineddata')],
        }
        # 对 tesseract 主二进制做完整 NEEDED
        for n, _, _ in elf_members:
            if n.endswith('/bin/tesseract') or n.endswith('/bin/ocr-watchdog'):
                add_native('offline-ocr.tar.gz', n,
                           tf.getmember(n).size, tf.extractfile(n).read())
    res['ocr_archive'] = ocr

    plugins = {}
    for p in ['libs/libjsapi_account_http.so', 'libs/libjsapi_pstore_license.so']:
        if p in names:
            d = z.read(p)
            info = elf_info(d)
            plugins[p] = {
                'size': len(d),
                'arch': arch_name(info),
                'needed': info['needed'] if info else [],
                'exports': sorted(set(
                    m.decode() for m in re.findall(rb'\b(custom_init_jsapis)\b', d)
                )),
            }
    res['plugins'] = plugins
    res['native'] = {
        'count': len(native),
        'items': sorted(native, key=lambda x: -x['size'])[:40],
    }

    return res


def print_summary(r):
    p = r['package']
    print('=' * 72)
    print('包: %s' % r['source'])
    print('  条目 %d  %d B  md5=%s' % (p['entries'], p['bytes'], p['md5']))
    m = r['manifest']
    print('  appid=%s appName=%s version=%s keys=%s cert=%d'
          % (m['appid'], m['appName'], m['version'], m['keys'], m['cert_count']))
    a = r['atoms']
    print('  js.bin %d / 解析成功 %d / atom 总数 %d / 空表 %d'
          % (a['bundles'], a['parsed'], a['total'], len(a['empty_bundles'])))
    print('-' * 72)
    print('模块矩阵:')
    print('  %-16s %6s %8s %6s' % ('module', 'bundles', 'app_so', 'cvi'))
    for k, v in r['module_matrix'].items():
        print('  %-16s %6d %8s %6s'
              % (k, v['bundles'], 'Y' if v['app_bridge_has'] else '-',
                 'Y' if v['cvi_has'] else '-'))
    print('  bridge classes app: %s' % ', '.join(r['bridge_classes']['app']))
    print('  bridge classes cvi: %s' % ', '.join(r['bridge_classes']['cvi']))
    print('  only_app: %s' % ', '.join(r['bridge_class_diff']['only_app']))
    print('  only_cvi: %s' % ', '.join(r['bridge_class_diff']['only_cvi']))
    print('  unused in JS: %s' % (r['unused_bridge_classes'] or '无'))
    print('-' * 72)
    ad = r['api_diff']
    print('API 差集: 唯一丢失标识符 %d' % ad['unique_lost_identifiers'])
    print('  方法型丢失: %s' % ', '.join(ad['method_like'][:30]))
    for t in ad['top_bundles']:
        print('  %-36s %3d  %s' % (t['bundle'], t['lost'], t['sample'][:6]))
    print('-' * 72)
    e = r['endpoints']
    print('端点: %d 个 URL / %d 个域名' % (e['total_urls'], len(e['domains'])))
    for k, v in list(e['domains'].items())[:20]:
        print('  %-30s %3d' % (k, v['count']))
    print('-' * 72)
    n = r['native']
    print('原生资产: %d 个 ELF' % n['count'])
    for it in n['items'][:20]:
        print('  %-50s %9d  %s' % (it['name'], it['size'], it['arch']))
    o = r.get('ocr_archive')
    if o:
        print('OCR 包: %d 条目 / 解压 %d B / ELF %d 个 / 架构 %s'
              % (o['members'], o['uncompressed_bytes'], o['elf_count'],
                 o['elf_arch']))
        print('  bin: %s' % o['binaries'])
        print('  models: %s' % o['models'])
    print('-' * 72)
    print('自描述字符串:')
    for ev in r.get('evidence_strings', [])[:12]:
        print('  [%s] %s' % (ev['bundle'], ev['text'][:120]))
    print('-' * 72)
    for k, v in r['plugins'].items():
        print('插件 %s: %d B  %s  needed=%s'
              % (k, v['size'], v['arch'], v['needed']))
    print('=' * 72)


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    amr = sys.argv[1]
    out = DEFAULT_OUT
    cvi = DEFAULT_CVI
    if '--json' in sys.argv:
        out = sys.argv[sys.argv.index('--json') + 1]
    if '--cvi' in sys.argv:
        cvi = sys.argv[sys.argv.index('--cvi') + 1]
    r = analyze(amr, cvi)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(r, f, ensure_ascii=False, indent=2)
    print_summary(r)
    print('JSON: %s' % out)


if __name__ == '__main__':
    main()
