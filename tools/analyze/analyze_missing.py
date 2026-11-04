
# --- repo-root guard：由目录整理脚本自动插入，保证数据路径始终按仓库根解析 ---
import os as _os
_ROOT = _os.path.dirname(_os.path.abspath(__file__))
while not _os.path.isdir(_os.path.join(_ROOT, '.git')) \
        and _os.path.dirname(_ROOT) != _ROOT:
    _ROOT = _os.path.dirname(_ROOT)
if _os.getcwd() != _ROOT:
    _os.chdir(_ROOT)
# --- repo-root guard end ---

import zipfile, json, re

amr_1222 = r'C:\Users\Ispark\Downloads\1.12.22.amr'
amr_1141 = 'releases/x7p/loli_v1.14.1.amr'

# v1.14.1 已有的模块
with zipfile.ZipFile(amr_1141, 'r') as z:
    v1141_modules = set(n for n in z.namelist() if n.endswith('.js.bin'))

# v1.12.22 中有但 v1.14.1 中没有的模块
with zipfile.ZipFile(amr_1222, 'r') as z:
    manifest = json.loads(z.read('manifest.json').decode('utf-8-sig'))
    print('=== v1.12.22 中 v1.14.1 缺少的 JS 模块 ===')
    missing = []
    for name in sorted(z.namelist()):
        if name.endswith('.js.bin') and name not in v1141_modules:
            info = z.getinfo(name)
            missing.append(name)
            print(f'  {name}: {info.file_size} bytes')

    # 分析每个缺失模块的内容
    print('\n=== 缺失模块内容分析 ===')
    for mod in missing:
        data = z.read(mod)
        text = data.decode('utf-8', errors='replace')
        readable = re.findall(r'[\x20-\x7e]{5,}', text)

        # 提取关键字符串
        keywords = []
        for s in readable:
            s = s.strip()
            if len(s) >= 5 and not all(c in '0123456789' for c in s):
                keywords.append(s)

        # 去重
        seen = set()
        unique = []
        for s in keywords:
            if s not in seen:
                seen.add(s)
                unique.append(s)

        print(f'\n--- {mod} ---')
        # 找播放器相关关键词
        for s in unique:
            if any(kw in s.lower() for kw in ['player', 'play', 'video', 'media', 'mp4', 'mp3', 'url', 'http', 'stream', 'format', 'code', 'h264', 'aac', 'subtitle', 'pause', 'resume', 'seek', 'volume', 'mute', 'fullscreen', 'speed', 'progress', 'duration', 'time', 'src', 'source']):
                if len(s) < 120:
                    print(f'  {s}')
