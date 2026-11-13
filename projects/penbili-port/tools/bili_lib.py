#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
loli 视频库管理工具

用法：
  python tools/bili_lib.py list                  # 列出库内条目（含文件大小）
  python tools/bili_lib.py check                 # 检查文件缺失（批量，快）
  python tools/bili_lib.py clean                 # 清理失效条目
  python tools/bili_lib.py remove <bvid>         # 删除指定条目
  python tools/bili_lib.py add <bvid> [<bvid>..] # 批量取流+下载+注册
"""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bili_fetch as bf

ADB = bf.ADB
DATAS = '/userdisk/loli/datas/bili_local_videos.db'


def sh(cmd, t=240):
    p = subprocess.run([ADB, 'shell', cmd], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=t)
    return (p.stdout or '') + (p.stderr or '')


def pull_db():
    local = os.path.join(os.environ['TEMP'], '_lib_work.json')
    if os.path.exists(local):
        os.remove(local)
    subprocess.run([ADB, 'pull', DATAS, local], capture_output=True, timeout=120)
    if not os.path.exists(local):
        raise SystemExit('拉取数据库失败')
    with open(local, 'rb') as f:
        return json.loads(f.read().decode('utf-8', 'replace')), local


def push_db(data, local):
    with open(local, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False)
    subprocess.run([ADB, 'push', local, DATAS], capture_output=True, timeout=120)


def stat_all(paths):
    """批量拿文件大小。

    两个坑：
    1) adb shell 回传的 stdout 会把中文文件名变成 '?'，不能用文件名当 key
    2) printf 输出会被切碎，按 token 对齐不可靠（换行会错位）

    做法：推一个小 shell 脚本到设备，输出「索引 大小」两列，按索引回填。
    返回 list，与输入 paths 一一对应（None = 缺失）。
    """
    result = [None] * len(paths)
    if not paths:
        return result

    BATCH = 25
    for base in range(0, len(paths), BATCH):
        chunk = paths[base:base + BATCH]
        lines = ['#!/bin/sh']
        for i, p in enumerate(chunk):
            q = p.replace("'", "'\\''")
            lines.append("s=$(wc -c < '%s' 2>/dev/null || echo 0); echo \"%d $s\"" % (q, i))
        remote = '/tmp/_stat_%d.sh' % base
        local = os.path.join(os.environ['TEMP'], '_stat_%d.sh' % base)
        with open(local, 'w', encoding='utf-8', newline='\n') as f:
            f.write('\n'.join(lines) + '\n')
        subprocess.run([ADB, 'push', local, remote], capture_output=True, timeout=60)
        res = sh('sh %s' % remote)
        for line in res.splitlines():
            parts = line.strip().split()
            if len(parts) == 2 and parts[0].isdigit() and parts[1].isdigit():
                idx = int(parts[0])
                sz = int(parts[1])
                if 0 <= idx < len(chunk) and sz > 0:
                    result[base + idx] = sz
    return result
    return result


def cmd_list(args):
    data, _ = pull_db()
    paths = [it.get('videoFile', '') for it in data]
    sizes = stat_all(paths)
    print('共 %d 条：' % len(data))
    print('%-16s %-4s %-10s %s' % ('bvid', 'OK', 'size', 'title'))
    print('-' * 88)
    total = 0
    missing = 0
    for idx, it in enumerate(data):
        sz = sizes[idx]
        if sz:
            total += sz
            mb = '%.1f MB' % (sz / 1048576.0)
        else:
            mb = 'MISSING'
            missing += 1
        print('%-16s %-4s %-10s %s' % (
            it.get('bvid', ''),
            'Y' if it.get('complete') else 'N',
            mb,
            (it.get('title') or '')[:40]))
    print('-' * 88)
    print('合计占用: %.1f MB   缺失: %d 条' % (total / 1048576.0, missing))
    return 0


def cmd_check(args):
    data, _ = pull_db()
    paths = [it.get('videoFile', '') for it in data]
    sizes = stat_all(paths)
    bad = [(i, it) for i, it in enumerate(data) if not sizes[i]]
    print('总 %d 条，文件缺失 %d 条' % (len(data), len(bad)))
    for i, it in bad[:20]:
        print('  缺失: %-16s %s' % (it.get('bvid'), (it.get('videoFile') or '')[:60]))
    if len(bad) > 20:
        print('  ... 还有 %d 条' % (len(bad) - 20))
    return 0


def cmd_clean(args):
    """只删除「文件确实不存在」的条目。

    注意：complete=false 只表示没有打完成标记，文件可能仍在、仍可播放，
    不能作为删除依据。必须同时满足：文件缺失 才删。
    """
    data, local = pull_db()
    paths = [it.get('videoFile', '') for it in data]
    sizes = stat_all(paths)

    keep, drop = [], []
    no_complete_but_ok = 0
    for i, it in enumerate(data):
        if sizes[i]:
            keep.append(it)
            if not it.get('complete'):
                no_complete_but_ok += 1
        else:
            drop.append(it)

    print('总 %d 条：文件存在 %d（其中 %d 条 complete=false 但文件在，保留），文件缺失 %d'
          % (len(data), len(keep), no_complete_but_ok, len(drop)))

    if not drop:
        print('没有需要清理的条目')
        return 0

    print('\n将删除以下 %d 条（文件缺失）：' % len(drop))
    for it in drop[:20]:
        print('  - %-16s %s' % (it.get('bvid'), (it.get('title') or '')[:40]))
    if len(drop) > 20:
        print('  ... 还有 %d 条' % (len(drop) - 20))

    if '--dry' in args:
        print('\n（--dry 模式，未写入设备）')
        return 0

    push_db(keep, local)
    print('\n已写回设备：%d -> %d' % (len(data), len(keep)))
    return 0


def cmd_remove(args):
    if not args:
        print('请指定 bvid')
        return 1
    target = args[0]
    data, local = pull_db()
    n0 = len(data)
    data = [it for it in data if it.get('bvid') != target]
    if len(data) == n0:
        print('未找到 %s' % target)
        return 1
    push_db(data, local)
    print('已删除 %s（%d -> %d）' % (target, n0, len(data)))
    return 0


def cmd_add(args):
    if not args:
        print('请指定至少一个 bvid')
        return 1
    reg = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bili_register.py')
    fail = 0
    for bvid in args:
        print('=' * 62)
        print('处理 %s' % bvid)
        print('=' * 62)
        r = subprocess.run([sys.executable, reg, bvid])
        if r.returncode != 0:
            fail += 1
            print('  [!] %s 失败' % bvid)
    print('\n完成：成功 %d，失败 %d' % (len(args) - fail, fail))
    return 0 if fail == 0 else 1


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    cmd = sys.argv[1]
    rest = sys.argv[2:]
    if cmd in ('-h', '--help', 'help'):
        print(__doc__)
        return 0
    table = {'list': cmd_list, 'check': cmd_check, 'clean': cmd_clean,
             'remove': cmd_remove, 'add': cmd_add}
    fn = table.get(cmd)
    if not fn:
        print('未知命令: %s' % cmd)
        print(__doc__)
        return 1
    return fn(rest)


if __name__ == '__main__':
    sys.exit(main())
