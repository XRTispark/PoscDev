
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import zipfile, json

amr_files = ['releases/x7p/loli_v1.12.103.amr', 'releases/x7p/loli_v1.12.106.amr', 'releases/x7p/loli_v1.12.113.amr', 'releases/x7p/loli_v1.12.115.amr', 'releases/x7p/loli_v1.12.117.amr', 'releases/x7p/loli_v1.12.136.amr', 'releases/x7p/loli_v1.12.171.amr', 'releases/x7p/loli_v1.13.1.amr', 'releases/x7p/loli_v1.13.38.amr', 'releases/x7p/loli_v1.14.1.amr']

for amr in amr_files:
    try:
        with zipfile.ZipFile(amr, 'r') as z:
            names = z.namelist()
            manifest = json.loads(z.read('manifest.json').decode('utf-8-sig'))
            print(f'\n=== {amr} (v{manifest["version"]}) ===')
            print(f'文件数: {len(names)}')
            # 找播放器/视频/音乐相关模块
            for name in sorted(names):
                if name.endswith('.js.bin') or name.endswith('.js'):
                    info = z.getinfo(name)
                    lower = name.lower()
                    if any(kw in lower for kw in ['player', 'video', 'music', 'media', 'fm', 'audio', 'mp3', 'play', 'tools_video', 'apps_music']):
                        print(f'  * {name}: {info.file_size} bytes')
            # 也列出所有 js.bin 文件
            print(f'  --- 全部 JS 模块 ---')
            for name in sorted(names):
                if name.endswith('.js.bin') or (name.endswith('.js') and not name.endswith('.json')):
                    info = z.getinfo(name)
                    print(f'    {name}: {info.file_size} bytes')
    except Exception as e:
        print(f'\n=== {amr} === 错误: {e}')
