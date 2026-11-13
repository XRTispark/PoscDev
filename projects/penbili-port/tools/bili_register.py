#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
把一个 B 站视频注册进 loli 的「B 站本地视频」库，让 loli 自己识别并播放。

流程：
 1. 取视频信息 + wbi 签名拿直链
 2. 下载 mp4 + 封面到 /userdisk/Favorite/bili/<bvid>/
 3. 追加条目到 bili_local_videos.db（先备份）
 4. 重启 loli 使其重新读取

用法：
  python tools/bili_register.py BV1ZCeb6NEyM
  python tools/bili_register.py BV1ZCeb6NEyM --no-download   # 复用已下载文件
"""
import os
import sys
import json
import subprocess
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bili_fetch as bf

ADB = bf.ADB
DATAS = '/userdisk/loli/datas/bili_local_videos.db'
FAV = '/userdisk/Favorite/bili'
LIBS = '/oem/YoudaoDictPen/output/libs'


def sh(cmd, timeout=240):
    p = subprocess.run([ADB, 'shell', cmd], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=timeout)
    return (p.stdout or '') + (p.stderr or '')


def pull(remote, local):
    subprocess.run([ADB, 'pull', remote, local], capture_output=True, timeout=120)
    return os.path.exists(local)


def safe_name(s, limit=80):
    """把标题变成安全的文件名。"""
    bad = '/\\:*?"<>|\n\r\t'
    out = ''.join('_' if c in bad else c for c in s)
    return out.strip()[:limit] or 'video'


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    if not args or args[0] in ('-h', '--help', 'help'):
        print(__doc__)
        return 0

    bvid = args[0]
    do_dl = '--no-download' not in sys.argv

    print('=== 1. 取视频信息与直链 ===')
    view = bf.get_view(bvid)
    print('  %s  cid=%s  duration=%s' % (view['title'], view['cid'], view['duration']))

    raw = bf.get_playurl(bvid, view['cid'])
    st = bf.pick_stream(raw)
    if not st.get('video'):
        raise SystemExit('取不到直链: %s' % st)
    print('  %sx%s  url=%.60s...' % (st.get('width'), st.get('height'), st['video']))

    name = safe_name(view['title'])
    rdir = '%s/%s' % (FAV, bvid)
    mp4 = '%s/%s.mp4' % (rdir, name)
    jpg = '%s/%s.jpg' % (rdir, name)

    if do_dl:
        print('\n=== 2. 建目录并下载 ===')
        sh('mkdir -p "%s"' % rdir)
        r = sh('curl -s -m 60 -H "Referer: https://www.bilibili.com/" '
               '-H "User-Agent: %s" -o "%s" "%s"; echo RC=$?; ls -l "%s"'
               % (bf.UA, mp4, st['video'], mp4))
        print('  ' + r.strip().replace('\n', '\n  '))
        if st.get('audio'):
            # loli 的视频是音画合一的 mp4；DASH 的音频是分开的，这里先只存视频
            print('  (音频流分开，当前 mp4 只含视频轨)')
        if view.get('pic'):
            sh('curl -s -m 30 -o "%s" "%s"' % (jpg, view['pic'].replace('http://', 'https://')))
            print('  封面已下载')

    print('\n=== 3. 更新 bili_local_videos.db ===')
    local_db = os.path.join(os.environ['TEMP'], '_bili_local_work.json')
    if not pull(DATAS, local_db):
        raise SystemExit('拉取数据库失败')
    if not os.path.exists(local_db + '.orig'):
        import shutil
        shutil.copy(local_db, local_db + '.orig')

    data = json.load(open(local_db, 'r', encoding='utf-8', errors='replace'))
    print('  现有条目: %d' % len(data))

    # 已存在则更新，否则追加
    entry = {
        'author': '',
        'author_mid': 0,
        'bvid': bvid,
        'complete': True,
        'cover': view.get('pic', ''),
        'coverFile': jpg,
        'danmaku': 0,
        'dir': rdir,
        'name': view['title'],
        'play': 0,
        'time': int(time.time() * 1000),
        'title': view['title'],
        'videoFile': mp4,
    }

    idx = None
    for i, it in enumerate(data):
        if isinstance(it, dict) and it.get('bvid') == bvid:
            idx = i
            break
    if idx is not None:
        data[idx] = entry
        print('  更新已有条目 #%d' % idx)
    else:
        data.append(entry)
        print('  追加新条目')

    with open(local_db, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)

    subprocess.run([ADB, 'push', local_db, DATAS], capture_output=True, timeout=120)
    print('  已写回设备')
    print('  ', sh('wc -c %s' % DATAS).strip())

    print('\n=== 4. 重启 loli 读取新库 ===')
    sh('LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli start 8001687764241341' % LIBS)
    time.sleep(3)
    print('  已启动')

    print('\n完成。bvid=%s' % bvid)
    print('  mp4: %s' % mp4)
    return 0


if __name__ == '__main__':
    sys.exit(main())
