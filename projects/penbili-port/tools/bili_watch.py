#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
loli 视频库批量同步（长时间运行）

按来源轮转，持续往 loli 视频库补充视频，直到达到目标条数或空间不足。

用法：
  # 目标新增 20 条，热门/排行榜/相关轮转
  python tools/bili_watch.py --target 20

  # 指定来源优先级与过滤
  python tools/bili_watch.py --target 30 --sources popular,ranking \
      --landscape --min-dur 60 --max-dur 900

  # 每轮之间等待（秒），适合挂后台慢慢跑
  python tools/bili_watch.py --target 50 --interval 60
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bili_fetch as bf
import bili_sync as sync

ADB = bf.ADB


def count_lib():
    data, _ = sync.pull_db()
    return len(data)


def run_once(source, args, want):
    """跑一次同步，返回本次新增数。"""
    cmd = [sys.executable,
           os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bili_sync.py'),
           '-s', source, '--limit', str(want),
           '--min-free-mb', str(args.min_free_mb),
           '--no-restart']
    if args.landscape:
        cmd.append('--landscape')
    if args.portrait:
        cmd.append('--portrait')
    if args.min_dur:
        cmd += ['--min-dur', str(args.min_dur)]
    if args.max_dur:
        cmd += ['--max-dur', str(args.max_dur)]
    if args.dry:
        cmd.append('--dry')
    if args.related_per:
        cmd += ['--related-per', str(args.related_per)]

    r = subprocess.run(cmd)
    return r.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--target', type=int, default=10, help='目标新增条数')
    ap.add_argument('--sources', default='popular,ranking,related')
    ap.add_argument('--interval', type=int, default=0, help='每轮等待秒数')
    ap.add_argument('--landscape', action='store_true')
    ap.add_argument('--portrait', action='store_true')
    ap.add_argument('--min-dur', type=int, default=0)
    ap.add_argument('--max-dur', type=int, default=0)
    ap.add_argument('--related-per', type=int, default=3)
    ap.add_argument('--min-free-mb', type=int, default=1200)
    ap.add_argument('--dry', action='store_true')
    args = ap.parse_args()

    sources = [s.strip() for s in args.sources.split(',') if s.strip()]
    start = count_lib()
    print('起始库内: %d 条，目标新增: %d' % (start, args.target))

    round_no = 0
    while True:
        cur = count_lib()
        gained = cur - start
        if gained >= args.target:
            print('\n达成目标：新增 %d 条（库 %d 条）' % (gained, cur))
            break

        free = sync.disk_free_mb()
        if free < args.min_free_mb:
            print('\n空间不足（剩余 %.0f MB），停止' % free)
            break

        src = sources[round_no % len(sources)]
        want = min(args.target - gained, 5)
        round_no += 1
        print('\n' + '=' * 62)
        print('第 %d 轮  来源=%s  还需 %d 条  剩余空间 %.0f MB'
              % (round_no, src, args.target - gained, free))
        print('=' * 62)

        rc = run_once(src, args, want)

        if args.dry:
            print('\n(--dry，跳过后续轮次)')
            break

        if args.interval and gained + 0 < args.target:
            print('\n等待 %d 秒...' % args.interval)
            time.sleep(args.interval)

        if round_no > 40:
            print('\n轮次上限，停止')
            break

    # 最后重启一次 loli 让新内容生效
    if not args.dry:
        print('\n重启 loli...')
        sync.sh('LD_LIBRARY_PATH=%s /usr/bin/miniapp_cli start 8001687764241341'
                % sync.LIBS)
        final = count_lib()
        print('最终库内: %d 条（净增 %d）' % (final, final - start))
    return 0


if __name__ == '__main__':
    sys.exit(main())
