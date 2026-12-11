# -*- coding: utf-8 -*-
"""列出词典笔上所有 appName=笔上DSH 的已安装小程序，读取各自 manifest 与 a/ 目录内容，
判断哪个是最终修复包、哪些是实验变体。"""
import subprocess, os, json

ADB = r'E:\A DL\adb.exe'
PKG_ROOT = '/userdisk/secondary/miniapp/data/mini_app/pkg'

def sh(cmd, timeout=120):
    """adb shell 命令，返回原始 bytes（避免 text 模式把中文按本地码页转坏）。"""
    p = subprocess.run([ADB, 'shell', cmd], capture_output=True, timeout=timeout)
    return p.stdout, p.stderr, p.returncode

def main():
    # 0) 设备连通性
    out, err, rc = sh('echo __OK__')
    print('echo:', out.decode('utf-8', 'replace').strip(), '| rc', rc)
    if b'__OK__' not in out:
        print('设备未认证或断连，需先 auth'); return

    # 1) 列出所有 appid 目录
    out, err, rc = sh('ls %s' % PKG_ROOT)
    ids = [x for x in out.decode('utf-8', 'replace').split() if x.strip()]
    print('\n已安装 appid 数量:', len(ids))

    # 2) 逐个读 manifest.json（cat 原始字节，Python 按 utf-8 解）
    hits = []
    for appid in ids:
        mf = '%s/%s/a/manifest.json' % (PKG_ROOT, appid)
        o, e, r = sh('cat %s 2>/dev/null' % mf)
        if not o.strip():
            continue
        try:
            obj = json.loads(o.decode('utf-8', 'replace'))
        except Exception:
            continue
        if obj.get('appName') == '笔上DSH':
            hits.append((appid, obj, mf))

    print('\n=== appName=笔上DSH 的包：%d 个 ===' % len(hits))
    for appid, obj, mf in sorted(hits):
        cert = obj.get('cert', {})
        mainfiles = list(cert.keys())
        print('\n--- appid %s ---' % appid)
        print('  version    :', obj.get('version'))
        print('  single-js-bundle:', obj.get('single-js-bundle'))
        print('  has props.addDesktop:', bool(obj.get('props', {}).get('addDesktop')) if isinstance(obj.get('props'), dict) else 'props=%r' % obj.get('props'))
        print('  cert 主文件:', mainfiles)
        for k, v in cert.items():
            print('     %s  size=%s md5=%s' % (k, v.get('size'), v.get('md5')))
        # a/ 目录实际文件
        o2, _, _ = sh('ls -l %s/%s/a/' % (PKG_ROOT, appid))
        print('  a/ 目录内容:')
        for line in o2.decode('utf-8', 'replace').splitlines():
            print('     ', line.strip())

    # 3) packages.json 里这些 appid 的条目（桌面图标链路）
    print('\n=== packages.json 中相关条目 ===')
    o, e, r = sh('cat /userdata/miniapp/data/mini_app/pkg/packages.json 2>/dev/null')
    if o.strip():
        try:
            pj = json.loads(o.decode('utf-8', 'replace'))
        except Exception as ex:
            print('  解析失败', ex); pj = None
        if pj:
            # 结构未知，递归找含这些 appid 的字典
            def walk(node, path=''):
                if isinstance(node, dict):
                    s = json.dumps(node, ensure_ascii=False)
                    if any(a in s for a, _, _ in hits) and len(s) < 2000:
                        for k, v in node.items():
                            if isinstance(v, str) and any(a == v for a, _, _ in hits):
                                print('  ', path, '=>', json.dumps(node, ensure_ascii=False)[:400])
                                return
                    for k, v in node.items():
                        walk(v, path + '/' + str(k))
                elif isinstance(node, list):
                    for i, v in enumerate(node):
                        walk(v, path + '[%d]' % i)
            walk(pj)

if __name__ == '__main__':
    main()
