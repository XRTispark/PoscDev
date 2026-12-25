# -*- coding: utf-8 -*-
"""証呔APP 3.4.0（arm64）-> CVI/ARM32 试移植包。

用法：
    python3 tools/rebuild/build_zhengchi_cvi.py <源 .amr>

做四件事：
  1. libs/libjsapi_bridge.so -> libs/installed_cvi_spell.so（模块名 Spell，对应本应用主链路）
  2. manifest 顶层补 "props": {}（S6 桌面点击黑屏的已知根因）
  3. 删除 assets/offline-ocr.tar.gz（全 AArch64/glibc，S6 不可执行）
  4. 同步 cert（只改被替换/删除的条目，其余原样保留）
输出：releases/cvi/証呔APP-3.4.0_cvi.amr，并做结构校验。
"""
import hashlib
import json
import os
import sys
import zipfile

CVI_SO = '/workspace/libs/installed_cvi_spell.so'
SO_KEY = 'libs/libjsapi_bridge.so'
DROP = {'assets/offline-ocr.tar.gz'}
OUT = '/workspace/releases/cvi/証呔APP-3.4.0_cvi.amr'


def build(src):
    cvi = open(CVI_SO, 'rb').read()
    cvi_md5 = hashlib.md5(cvi).hexdigest()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)

    with zipfile.ZipFile(src) as zin:
        m = json.loads(zin.read('manifest.json').decode('utf-8-sig'))
        cert = m['cert']
        cert[SO_KEY] = {'size': len(cvi), 'md5': cvi_md5}
        for k in DROP:
            cert.pop(k, None)
        m['props'] = {}
        new_manifest = json.dumps(m, indent=2, ensure_ascii=False)

        with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                name = item.filename
                if name in DROP:
                    continue
                if name == SO_KEY:
                    zout.writestr(item, cvi)
                elif name == 'manifest.json':
                    zout.writestr(item, new_manifest.encode('utf-8'))
                else:
                    zout.writestr(item, zin.read(name))
    return cvi_md5


def verify():
    with zipfile.ZipFile(OUT) as z:
        assert z.testzip() is None, 'ZIP 损坏'
        names = set(z.namelist())
        m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
        cert = m['cert']
        miss = [k for k in cert if k not in names]
        bad = [k for k, v in cert.items()
               if hashlib.md5(z.read(k)).hexdigest() != v['md5'] or len(z.read(k)) != v['size']]
        assert not miss and not bad, (miss, bad)
        so = z.read(SO_KEY)
        assert len(so) == 9477652 and hashlib.md5(so).hexdigest().startswith('55c1e593')
        assert m.get('props') == {}
        tags = {n: z.read(n)[:1].hex() for n in names if n.endswith('.js.bin')}
        assert tags and set(tags.values()) == {'01'}
        print('OK  entries=%d cert=%d js.bin=%d appid=%s version=%s'
              % (len(names), len(cert), len(tags), m['appid'], m['version']))
        print('OK  size=%d md5=%s' % (os.path.getsize(OUT),
                                      hashlib.md5(open(OUT, 'rb').read()).hexdigest()))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    print('cvi so md5:', build(sys.argv[1]))
    verify()
    print('OUT:', OUT)
