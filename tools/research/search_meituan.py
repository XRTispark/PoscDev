
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import zipfile, os

amr_files = [
    'releases/x7p/loli_v1.13.38.amr',
    'releases/x7p/loli_v1.12.171.amr',
    'releases/x7p/loli_v1.13.1.amr',
    'releases/x7p/loli_v1.12.136.amr',
    'releases/x7p/loli_v1.12.117.amr',
    'releases/x7p/loli_v1.12.115.amr',
    'releases/x7p/loli_v1.12.113.amr',
    'releases/x7p/loli_v1.12.106.amr',
    'releases/x7p/loli_v1.12.103.amr',
    'releases/x7p/bixia-qq-rk-0.1.0.amr',
    'releases/cvi/yllq.amr',
    'releases/cvi/8001779591038449.amr',
    'releases/cvi/reference_app.amr',
]

keywords = [b'meituan', b'Meituan', b'\xe7\xbe\x8e\xe5\x9b\xa2', b'\xe5\xa4\x96\xe5\x8d\x96', b'\xe5\x9b\xa2\xe8\xb4\xad', b'mt_', b'meituan.com', b'i.meituan', b'waimai', b'\xe9\xa3\x9f\xe7\x89\xa9']

for amr in amr_files:
    if not os.path.isfile(amr):
        continue
    found = False
    try:
        with zipfile.ZipFile(amr, 'r') as z:
            for fname in z.namelist():
                if fname.endswith('.js') or fname.endswith('.js.bin') or fname.endswith('.json'):
                    data = z.read(fname)
                    for kw in keywords:
                        if kw in data:
                            if not found:
                                print(f'\n=== {amr} ===')
                                found = True
                            # 找上下文
                            pos = data.find(kw)
                            start = max(0, pos - 40)
                            end = min(len(data), pos + len(kw) + 60)
                            context = data[start:end]
                            try:
                                text = context.decode('utf-8', errors='replace')
                            except:
                                text = repr(context)
                            print(f'  {fname}: [{kw}] ...{text}...')
    except Exception as e:
        pass

if not any(True for _ in []):
    print('搜索完成')
