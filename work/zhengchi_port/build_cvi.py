# -*- coding: utf-8 -*-
"""証呔APP 3.4.0 (arm64) -> CVI/ARM32 试移植包构建。

做四件事：
  1. libs/libjsapi_bridge.so -> installed_cvi_spell.so（注册模块名 Spell，对应本应用主链路）
  2. manifest 顶层补 "props": {}（S6 桌面点击黑屏的已知根因）
  3. 删除 assets/offline-ocr.tar.gz（全 AArch64/glibc 死重）
  4. 同步 cert（只改被替换/删除的条目，其余原样保留）
"""
import hashlib
import json
import os
import shutil
import zipfile

SRC = '/workspace/.uploads/76568f6c-1500-4cf9-ac6c-f61668516f99_証呔APP-3.4.0-arm64.amr'
CVI_SO = '/workspace/libs/installed_cvi_spell.so'
OUT_DIR = '/workspace/work/zhengchi_port'
OUT = os.path.join(OUT_DIR, '証呔APP-3.4.0_cvi.amr')

SO_KEY = 'libs/libjsapi_bridge.so'
DROP = {'assets/offline-ocr.tar.gz'}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    cvi = open(CVI_SO, 'rb').read()
    cvi_md5 = hashlib.md5(cvi).hexdigest()
    print('CVI so: %d B md5=%s' % (len(cvi), cvi_md5))

    with zipfile.ZipFile(SRC) as zin:
        raw_manifest = zin.read('manifest.json')
        m = json.loads(raw_manifest.decode('utf-8-sig'))
        cert = m['cert']

        # 1) bridge 条目更新；3) OCR 条目删除
        assert SO_KEY in cert, 'cert 里没有 bridge'
        cert[SO_KEY]['size'] = len(cvi)
        cert[SO_KEY]['md5'] = cvi_md5
        dropped = [k for k in DROP if k in cert]
        for k in dropped:
            del cert[k]

        # 2) 补 props（必须是空对象，不是 null）
        m['props'] = {}

        new_manifest = json.dumps(m, indent=2, ensure_ascii=False)

        # 重建：保持原条目顺序，manifest 用新内容，OCR 直接跳过
        written = 0
        with zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                name = item.filename
                if name in DROP:
                    print('drop  %-40s %d B' % (name, item.file_size))
                    continue
                if name == SO_KEY:
                    zout.writestr(item, cvi)
                    print('swap  %-40s %d -> %d B' % (name, item.file_size, len(cvi)))
                elif name == 'manifest.json':
                    zout.writestr(item, new_manifest.encode('utf-8'))
                    print('patch %-40s +props, cert=%d' % (name, len(cert)))
                else:
                    zout.writestr(item, zin.read(name))
                written += 1

    print('written entries: %d' % written)
    print('OUT: %s %d B (%.2f MB)' % (OUT, os.path.getsize(OUT),
                                      os.path.getsize(OUT) / 1048576))


if __name__ == '__main__':
    main()
