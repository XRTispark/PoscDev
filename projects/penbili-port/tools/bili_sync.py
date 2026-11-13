#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
loli 视频库自动同步工具

在没有 loli 账号的前提下，自动发现 B 站视频 → 取直链 → 下载 → 注册进 loli 视频库。

视频来源（未登录均可用）：
  popular    热门
  ranking    排行榜
  related    相关推荐（以已有视频为种子扩散）
  manual     手动指定 BVID / 读取文件

用法：
  # 同步热门 10 条
  python tools/bili_sync.py -s popular --limit 10

  # 同步排行榜前 20（只要横屏、时长 1-10 分钟）
  python tools/bili_sync.py -s ranking --limit 20 --landscape --min-dur 60 --max-dur 600

  # 以库内已有视频为种子，扩散相关推荐（每个种子取 3 条）
  python tools/bili_sync.py -s related --limit 15 --related-per 3

  # 从文件读取 BVID 列表
  python tools/bili_sync.py -s manual -f bvids.txt

  # 只演练不下载
  python tools/bili_sync.py -s popular --limit 5 --dry

  # 只看会做什么，不实际写库
  python tools/bili_sync.py -s popular --limit 5 --plan
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bili_fetch as bf

ADB = bf.ADB
DATAS = '/userdisk/loli/datas/bili_local_videos.db'
FAV = '/userdisk/Favorite/bili'
LIBS = '/oem/YoudaoDictPen/output/libs'
STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sync_state.json')


# ---------------------------------------------------------------- 设备操作

def sh(cmd, t=300):
    p = subprocess.run([ADB, 'shell', cmd], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=t)
    return (p.stdout or '') + (p.stderr or '')


def pull_db():
    local = os.path.join(os.environ['TEMP'], '_sync_lib.json')
    if os.path.exists(local):
        os.remove(local)
    subprocess.run([ADB, 'pull', DATAS, local], capture_output=True, timeout=180)
    if not os.path.exists(local):
        raise SystemExit('拉取视频库失败')
    with open(local, 'rb') as f:
        return json.loads(f.read().decode('utf-8', 'replace')), local


def push_db(data, local):
    with open(local, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    subprocess.run([ADB, 'push', local, DATAS], capture_output=True, timeout=180)


def disk_free_mb():
    """返回 /userdisk 剩余 MB；设备不可达时返回 None（区别于「空间为 0」）。"""
    out = sh("df -k /userdisk 2>/dev/null | tail -1")
    if 'no devices' in out or 'not found' in out.lower():
        return None
    parts = out.split()
    if len(parts) >= 4 and parts[3].isdigit():
        return int(parts[3]) / 1024.0
    return None


def device_online():
    p = subprocess.run([ADB, 'devices'], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=30)
    return '\tdevice' in (p.stdout or '')


# ---------------------------------------------------------------- 发现视频

def api_json(url, tag='d'):
    raw = bf.http_get(url, tag=tag)
    try:
        return json.loads(raw)
    except Exception:
        return None


def discover_popular(limit):
    out = []
    pn = 1
    while len(out) < limit and pn <= 5:
        j = api_json('https://api.bilibili.com/x/web-interface/popular?ps=20&pn=%d' % pn,
                     'pop%d' % pn)
        if not j or j.get('code') != 0:
            break
        lst = (j.get('data') or {}).get('list') or []
        if not lst:
            break
        for it in lst:
            out.append({
                'bvid': it.get('bvid'),
                'title': it.get('title', ''),
                'author': (it.get('owner') or {}).get('name', ''),
                'duration': it.get('duration', 0),
                'pic': it.get('pic', ''),
                'src': 'popular',
            })
            if len(out) >= limit:
                break
        pn += 1
    return out[:limit]


def discover_ranking(limit):
    out = []
    j = api_json('https://api.bilibili.com/x/web-interface/ranking/v2?rid=0&type=all', 'rank')
    if j and j.get('code') == 0:
        lst = (j.get('data') or {}).get('list') or []
        for it in lst:
            out.append({
                'bvid': it.get('bvid'),
                'title': it.get('title', ''),
                'author': (it.get('owner') or {}).get('name', ''),
                'duration': it.get('duration', 0),
                'pic': it.get('pic', ''),
                'src': 'ranking',
            })
            if len(out) >= limit:
                break
    return out


def discover_related(limit, per_seed, existing):
    """以库内已有 bvid 为种子，扩散相关推荐。"""
    seeds = [it.get('bvid') for it in existing if it.get('bvid')]
    # 取最近的若干个做种子
    seeds = seeds[-12:][::-1]
    seen = {it.get('bvid') for it in existing}
    out = []
    for s in seeds:
        if len(out) >= limit:
            break
        j = api_json('https://api.bilibili.com/x/web-interface/archive/related?bvid=%s' % s,
                     'rel_%s' % s)
        if not j or j.get('code') != 0:
            continue
        lst = j.get('data') or []
        got = 0
        for it in lst:
            bv = it.get('bvid')
            if not bv or bv in seen:
                continue
            seen.add(bv)
            out.append({
                'bvid': bv,
                'title': it.get('title', ''),
                'author': (it.get('owner') or {}).get('name', ''),
                'duration': it.get('duration', 0),
                'pic': it.get('pic', ''),
                'src': 'related:' + s,
            })
            got += 1
            if got >= per_seed or len(out) >= limit:
                break
    return out[:limit]


def load_manual(path):
    if not os.path.exists(path):
        raise SystemExit('文件不存在: %s' % path)
    out = []
    with open(path, 'r', encoding='utf-8', errors='replace') as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            m = re.search(r'(BV[0-9A-Za-z]{10})', line)
            if m:
                out.append({'bvid': m.group(1), 'title': '', 'author': '',
                            'duration': 0, 'pic': '', 'src': 'manual'})
    return out


# ---------------------------------------------------------------- 过滤

def probe_meta(bvid):
    """用 pagelist 拿 cid/duration/dimension。"""
    try:
        j = api_json('https://api.bilibili.com/x/player/pagelist?bvid=%s' % bvid,
                     'pl_' + bvid[-6:])
        if not j or j.get('code') != 0:
            return None
        p = (j.get('data') or [{}])[0]
        dim = p.get('dimension') or {}
        return {
            'cid': p.get('cid'),
            'duration': p.get('duration'),
            'width': dim.get('width'),
            'height': dim.get('height'),
            'rotate': dim.get('rotate', 0),
        }
    except Exception:
        return None


def passes(meta, args):
    if not meta:
        return False, 'no-meta'
    d = meta.get('duration') or 0
    if args.min_dur and d < args.min_dur:
        return False, 'dur<%d' % args.min_dur
    if args.max_dur and d > args.max_dur:
        return False, 'dur>%d' % args.max_dur
    w, h = meta.get('width') or 0, meta.get('height') or 0
    if args.landscape and not (w >= h and w > 0):
        return False, 'not-landscape'
    if args.portrait and not (h > w and h > 0):
        return False, 'not-portrait'
    return True, 'ok'


# ---------------------------------------------------------------- 下载并注册

def safe_name(s, limit=70):
    bad = '/\\:*?"<>|\n\r\t'
    out = ''.join('_' if c in bad else c for c in s)
    return out.strip()[:limit] or 'video'


def register(item, meta, args):
    bvid = item['bvid']
    title = item.get('title') or (meta or {}).get('part') or bvid
    name = safe_name(title)
    rdir = '%s/%s' % (FAV, bvid)
    mp4 = '%s/%s.mp4' % (rdir, name)
    jpg = '%s/%s.jpg' % (rdir, name)

    raw = bf.get_playurl(bvid, meta['cid'])
    st = bf.pick_stream(raw)
    if not st.get('video'):
        return None, 'no-stream'

    if not args.dry:
        sh('mkdir -p "%s"' % rdir)
        r = sh('curl -s -m 120 -H "Referer: https://www.bilibili.com/" '
               '-H "User-Agent: %s" -o "%s" "%s"; wc -c < "%s" 2>/dev/null'
               % (bf.UA, mp4, st['video'], mp4))
        sz = r.strip().split()[-1] if r.strip() else '0'
        if not sz.isdigit() or int(sz) < 100000:
            return None, 'download-failed(%s)' % sz
        pic = item.get('pic') or ''
        if pic:
            sh('curl -s -m 40 -o "%s" "%s"' % (jpg, pic.replace('http://', 'https://')))

    return {
        'author': item.get('author', ''),
        'author_mid': 0,
        'bvid': bvid,
        'complete': True,
        'cover': item.get('pic', ''),
        'coverFile': jpg,
        'danmaku': 0,
        'dir': rdir,
        'name': title,
        'play': 0,
        'time': int(time.time() * 1000),
        'title': title,
        'videoFile': mp4,
    }, 'ok'


# ---------------------------------------------------------------- 状态记录

def load_state():
    if os.path.exists(STATE):
        try:
            with open(STATE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            pass
    return {'done': [], 'failed': []}


def save_state(state):
    state['done'] = state['done'][-2000:]
    state['failed'] = state['failed'][-500:]
    with open(STATE, 'w', encoding='utf-8') as f:
        json.dump(state, f, ensure_ascii=False, indent=1)


# ---------------------------------------------------------------- 主流程

def main():
    ap = argparse.ArgumentParser(description='loli 视频库自动同步')
    ap.add_argument('-s', '--source', default='popular',
                    choices=['popular', 'ranking', 'related', 'manual'])
    ap.add_argument('--limit', type=int, default=10)
    ap.add_argument('--related-per', type=int, default=3)
    ap.add_argument('-f', '--file', default='bvids.txt')
    ap.add_argument('--landscape', action='store_true', help='只要横屏')
    ap.add_argument('--portrait', action='store_true', help='只要竖屏')
    ap.add_argument('--min-dur', type=int, default=0, help='最短时长(秒)')
    ap.add_argument('--max-dur', type=int, default=0, help='最长时长(秒)')
    ap.add_argument('--min-free-mb', type=int, default=800, help='低于此剩余空间则停止')
    ap.add_argument('--dry', action='store_true', help='不下载')
    ap.add_argument('--plan', action='store_true', help='只列计划')
    ap.add_argument('--no-restart', action='store_true', help='不重启 loli')
    args = ap.parse_args()

    print('=== 0. 环境检查 ===')
    if not device_online():
        raise SystemExit('设备未连接（adb devices 无 device）。请检查数据线与认证。')

    free = disk_free_mb()
    if free is None:
        print('  /userdisk 剩余: 未知（df 解析失败）')
    else:
        print('  /userdisk 剩余: %.0f MB' % free)
        # 只有真要下载时才拦空间；--plan / --dry 不受限
        if not (args.plan or args.dry) and free < args.min_free_mb:
            raise SystemExit('剩余空间不足 %d MB，停止' % args.min_free_mb)

    existing, local = pull_db()
    print('  库内现有: %d 条' % len(existing))
    existing_bv = {it.get('bvid') for it in existing}

    print('\n=== 1. 发现视频 (source=%s) ===' % args.source)
    if args.source == 'popular':
        cands = discover_popular(args.limit * 3)
    elif args.source == 'ranking':
        cands = discover_ranking(args.limit * 3)
    elif args.source == 'related':
        cands = discover_related(args.limit * 3, args.related_per, existing)
    else:
        cands = load_manual(args.file)
    print('  候选: %d' % len(cands))

    state = load_state()

    print('\n=== 2. 过滤 ===')
    picked = []
    for it in cands:
        bv = it['bvid']
        if bv in existing_bv:
            print('  skip %-14s 已在库' % bv)
            continue
        if bv in state['failed']:
            print('  skip %-14s 之前失败过' % bv)
            continue
        meta = probe_meta(bv)
        ok, why = passes(meta, args)
        mark = 'OK ' if ok else '-- '
        print('  %s%-14s %-6s %sx%s %ss  %s' % (
            mark, bv, why,
            (meta or {}).get('width'), (meta or {}).get('height'),
            (meta or {}).get('duration'),
            (it.get('title') or '')[:34]))
        if ok:
            it['meta'] = meta
            picked.append(it)
        if len(picked) >= args.limit:
            break

    print('\n=== 3. 计划 %d 条 ===' % len(picked))
    if args.plan:
        for it in picked:
            print('  %s  %s' % (it['bvid'], (it.get('title') or '')[:50]))
        print('\n(--plan 模式，未执行)')
        return 0

    print('\n=== 4. 下载并注册 ===')
    added = 0
    for i, it in enumerate(picked, 1):
        bv = it['bvid']
        print('  [%d/%d] %s %s' % (i, len(picked), bv, (it.get('title') or '')[:36]))
        try:
            entry, why = register(it, it['meta'], args)
        except Exception as e:
            entry, why = None, 'exception:%s' % str(e)[:40]

        if entry:
            existing.append(entry)
            state['done'].append(bv)
            added += 1
            print('        -> 已注册 (%s)' % why)
        else:
            state['failed'].append(bv)
            print('        -> 失败 (%s)' % why)

        # 每 3 条写一次库，避免中途丢进度
        if added and added % 3 == 0 and not args.dry:
            push_db(existing, local)

    print('\n=== 5. 写回 ===')
    if args.dry:
        print('  (--dry，未写库)')
    else:
        push_db(existing, local)
        print('  库: %d 条' % len(existing))
        if added and not args.no_restart:
            sh('LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli start 8001687764241341' % LIBS)
            print('  已重启 loli')

    save_state(state)
    print('\n完成：新增 %d 条，失败 %d 条' % (added, len(state['failed'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
