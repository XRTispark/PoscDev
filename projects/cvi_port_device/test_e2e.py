# -*- coding: utf-8 -*-
"""端到端验证驱动：把 zip_writer.js + port_core.js + 设备 shell 模拟拼接成单个
   JS 文件交给 qjs 执行，验证移植流程产出的 amr 是否合法。

用法: python projects/cvi_port_device/test_e2e.py
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
QJS = os.path.join(ROOT, 'vendor', 'quickjs-win64', 'bin', 'qjs.exe')

SRC_AMR = os.path.join(ROOT, 'releases', 'x7p', 'loli_v1.17.10.amr')
CVI_SO = os.path.join(ROOT, 'libs', 'installed_cvi_spell.so')


def js(v):
    return json.dumps(v, ensure_ascii=False)


def build_seed(work):
    seed_dir = os.path.join(work, 'seed')
    os.makedirs(seed_dir, exist_ok=True)
    out_dir = os.path.join(work, 'workdir', 'output')
    os.makedirs(out_dir, exist_ok=True)

    with zipfile.ZipFile(SRC_AMR) as z:
        names = z.namelist()
        infos = z.infolist()
        z.extractall(seed_dir)
        manifest_text = z.read('manifest.json').decode('utf-8-sig')

    total = sum(i.file_size for i in infos)

    lines = ['Archive:  ' + SRC_AMR,
             '  Length      Date    Time    Name',
             '---------  ---------- -----   ----']
    for i in infos:
        lines.append('%9d  2024-01-01 12:00   %s' % (i.file_size, i.filename))
    lines.append('---------                     -------')
    lines.append('%9d                     %d files' % (total, len(infos)))
    list_text = '\n'.join(lines) + '\n'

    vlines = [' Length   Method    Size  Cmpr    Date    Time   CRC-32   Name',
              '--------  ------  ------- ---- ---------- ----- --------  ----']
    for i in infos:
        pct = int(100 - (i.compress_size * 100.0 / max(i.file_size, 1)))
        vlines.append('%8d  Defl:N %8d %3d%% 2024-01-01 12:00 %08x  %s'
                      % (i.file_size, i.compress_size, pct, i.CRC, i.filename))
    vlines.append('--------          ------- ----                             -------')
    vlines.append('%8d          %8d   0%%                           %d files'
                  % (total, sum(i.compress_size for i in infos), len(infos)))
    v_text = '\n'.join(vlines) + '\n'

    return {
        'amrPath': SRC_AMR.replace('\\', '/'),
        'cviSo': CVI_SO.replace('\\', '/'),
        'cviSize': os.path.getsize(CVI_SO),
        'extractedDir': seed_dir.replace('\\', '/'),
        'files': names,
        'manifestText': manifest_text,
        'listText': list_text,
        'vText': v_text,
        'outAmr': os.path.join(out_dir, 'loli_v1.17.10_cvi.amr').replace('\\', '/'),
        'workRoot': os.path.join(work, 'workdir').replace('\\', '/'),
        'scanDir': work.replace('\\', '/'),
    }, os.path.join(out_dir, 'loli_v1.17.10_cvi.amr')


def main():
    for p in (SRC_AMR, CVI_SO, QJS):
        if not os.path.exists(p):
            print('缺少依赖:', p)
            return 1

    work = tempfile.mkdtemp(prefix='cvi_e2e_')
    seed, out_amr = build_seed(work)

    def read(p):
        with open(p, encoding='utf-8') as f:
            return f.read()

    zipw = read(os.path.join(HERE, 'src', 'zip_writer.js'))
    core = read(os.path.join(HERE, 'src', 'port_core.js'))
    harness = read(os.path.join(HERE, 'test_e2e.js'))

    # 覆盖设备路径常量
    core = core.replace("var WORK_ROOT = '/userdisk/cvi_port';",
                        'var WORK_ROOT = %s;' % js(seed['workRoot']))
    core = core.replace("var OUT_DIR = '/userdisk/cvi_port/output';",
                        'var OUT_DIR = %s;' % js(seed['workRoot'] + '/output'))
    core = core.replace("var SCAN_DIR = '/userdisk';",
                        'var SCAN_DIR = %s;' % js(seed['scanDir']))

    # harness 顶部声明 SEED
    harness = harness.replace('var SEED = null;   // 由 runner 注入', '')
    harness = harness.replace('var SEED = null;', '')
    head = 'var SEED = %s;\n' % js(seed)

    # 顺序：SEED -> zip_writer -> port_core -> harness(重定义 sh 为模拟版)
    big = head + zipw + '\n' + core + '\n' + harness
    run_js = os.path.join(work, 'run.js')
    with open(run_js, 'w', encoding='utf-8', newline='\n') as f:
        f.write(big)

    print('seed    :', seed['extractedDir'])
    print('work    :', work)
    print('out     :', out_amr)
    print('run.js  : %d bytes' % len(big))
    print('-' * 62)

    proc = subprocess.run([QJS, '--std', run_js], capture_output=True, text=True,
                          encoding='utf-8', errors='replace', timeout=3600)
    print(proc.stdout)
    if proc.stderr:
        print('--- stderr ---')
        print(proc.stderr[:3000])

    if not os.path.exists(out_amr):
        print('\n[失败] 输出文件不存在')
        return 1

    print('=' * 62)
    print('用 Python zipfile 校验产物：')
    ok = True
    with zipfile.ZipFile(out_amr) as z:
        bad_crc = z.testzip()
        print('  testzip   :', bad_crc or 'OK')
        if bad_crc:
            ok = False
        m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
        bad = []
        for fname, c in m['cert'].items():
            if fname not in z.namelist():
                bad.append(fname + ' (缺失)')
                continue
            d = z.read(fname)
            if len(d) != c['size'] or hashlib.md5(d).hexdigest() != c['md5']:
                bad.append(fname)
        print('  cert      :', '全部 %d 项通过' % len(m['cert']) if not bad else '失败 %s' % bad[:5])
        if bad:
            ok = False
        so = z.read('libs/libjsapi_bridge.so')
        print('  .so       : %d bytes, md5=%s' % (len(so), hashlib.md5(so).hexdigest()))
        print('  .so 32bit :', so[4] == 1)
        print('  appName   :', m.get('appName'), '| appid:', m.get('appid'), '| v:', m.get('version'))
        print('  entries   :', len(z.namelist()))
        # 与源包逐文件比对（除 .so 与 manifest 外应完全一致）
        with zipfile.ZipFile(SRC_AMR) as z0:
            diff = []
            for n in z0.namelist():
                if n in ('manifest.json', 'libs/libjsapi_bridge.so'):
                    continue
                if n not in z.namelist():
                    diff.append(n + ' (丢失)')
                    continue
                if z0.read(n) != z.read(n):
                    diff.append(n + ' (内容不同)')
            print('  其余文件  :', '与源包一致' if not diff else '差异 %s' % diff[:5])
            if diff:
                ok = False
    print('=' * 62)
    print('[成功] 移植产物合法' if ok else '[失败] 见上方差异')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
