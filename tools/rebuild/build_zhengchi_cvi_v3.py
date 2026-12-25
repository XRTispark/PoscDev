# -*- coding: utf-8 -*-
"""証呔APP 3.4.0（arm64）-> CVI/ARM32 试移植包 v3（pstore_license 改用 Promise 占位库）。

相对 v1 的变化：
  - libs/libjsapi_account_http.so -> ARM32 占位库（让 desktop/tools_settings 的
    top-level import 能加载成功，请求统一返回 NETWORK 降级）
  - libs/libjsapi_pstore_license.so -> ARM32 真实现（取自 pstore-glibc-S.amr，API 一致）
  - props 由 {} 改为完整 addDesktop 平台表（设备桌面图标与启动链路需要）

用法：
    python3 tools/rebuild/build_zhengchi_cvi_v2.py <源 .amr>
输出：releases/cvi/証呔APP-3.4.0_cvi_v3.amr
"""
import hashlib
import json
import os
import sys
import zipfile

CVI_SO = '/workspace/libs/installed_cvi_spell.so'
ACCOUNT_SO = '/workspace/work/zhengchi_port/libjsapi_account_http.so'
PSTORE_SO = '/workspace/work/zhengchi_port/libjsapi_pstore_license_stub.so'
DROP = {'assets/offline-ocr.tar.gz'}
OUT = '/workspace/releases/cvi/証呔APP-3.4.0_cvi_v3.amr'

PLATFORMS = [
    'almond_platform', 'apollo_platform', 'cherry_platform', 'coco_platform',
    'd2_platform', 'd3_platform', 'exam_platform', 'hermes_platform',
    'hermes_plus_platform', 'kiwi_platform', 'mango_platform', 'melon_platform',
    'olive_platform', 'orange_platform', 'p6_platform', 'peach_platform',
    'pear_platform', 'pineapple_platform', 'plum_platform', 'popcorn_platform',
    'x3s_platform', 'y02_1_platform', 'y02_platform', 'y03_platform',
    'y05_platform', 'y06_platform', 'y07_platform', 'y08_platform',
    'y09_platform', 'y09p_platform', 'y11_platform', 'y24_platform',
]
PROPS = {'addDesktop': {p: True for p in PLATFORMS}}


def md5(b):
    return hashlib.md5(b).hexdigest()


def build(src):
    repl = {
        'libs/libjsapi_bridge.so': open(CVI_SO, 'rb').read(),
        'libs/libjsapi_account_http.so': open(ACCOUNT_SO, 'rb').read(),
        'libs/libjsapi_pstore_license.so': open(PSTORE_SO, 'rb').read(),
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)

    with zipfile.ZipFile(src) as zin:
        m = json.loads(zin.read('manifest.json').decode('utf-8-sig'))
        cert = m['cert']
        for k, data in repl.items():
            assert k in cert, 'cert 缺少 ' + k
            cert[k] = {'size': len(data), 'md5': md5(data)}
        for k in DROP:
            cert.pop(k, None)
        m['props'] = PROPS
        new_manifest = json.dumps(m, indent=2, ensure_ascii=False)

        with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                name = item.filename
                if name in DROP:
                    continue
                if name in repl:
                    zout.writestr(item, repl[name])
                elif name == 'manifest.json':
                    zout.writestr(item, new_manifest.encode('utf-8'))
                else:
                    zout.writestr(item, zin.read(name))
    return repl


def verify():
    with zipfile.ZipFile(OUT) as z:
        assert z.testzip() is None, 'ZIP 损坏'
        names = set(z.namelist())
        m = json.loads(z.read('manifest.json').decode('utf-8-sig'))
        cert = m['cert']
        miss = [k for k in cert if k not in names]
        bad = [k for k, v in cert.items()
               if md5(z.read(k)) != v['md5'] or len(z.read(k)) != v['size']]
        assert not miss and not bad, (miss, bad)
        assert m['props'] == PROPS
        tags = {n: z.read(n)[:1].hex() for n in names if n.endswith('.js.bin')}
        assert tags and set(tags.values()) == {'01'}
        for n in ['libs/libjsapi_bridge.so', 'libs/libjsapi_account_http.so',
                  'libs/libjsapi_pstore_license.so']:
            d = z.read(n)
            assert d[:4] == b'\x7fELF' and d[4] == 1 and \
                int.from_bytes(d[18:20], 'little') == 40, n + ' 不是 ARM32'
        print('OK  entries=%d cert=%d js.bin=%d appid=%s version=%s'
              % (len(names), len(cert), len(tags), m['appid'], m['version']))
        for n in ['libs/libjsapi_bridge.so', 'libs/libjsapi_account_http.so',
                  'libs/libjsapi_pstore_license.so']:
            d = z.read(n)
            print('OK  %-36s %9d B md5=%s' % (n, len(d), md5(d)))
        print('OK  size=%d md5=%s' % (os.path.getsize(OUT),
                                      md5(open(OUT, 'rb').read())))


if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    build(sys.argv[1])
    verify()
    print('OUT:', OUT)
