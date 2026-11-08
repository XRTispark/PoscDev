#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
B 站 wbi 签名 + 取播放直链（未登录也能取，只是画质受限）

用法:
    python tools/bili_fetch.py BV1ZCeb6NEyM
    python tools/bili_fetch.py BV1ZCeb6NEyM --json
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse

# wbi 混淆表（B 站前端固定常量）
MIXIN_KEY_ENC_TAB = [
    46, 47, 18, 2, 53, 8, 23, 32, 15, 50, 10, 31, 58, 3, 45, 35, 27, 43, 5, 49,
    33, 9, 42, 19, 29, 28, 14, 39, 12, 38, 41, 13, 37, 48, 7, 16, 24, 55, 40,
    61, 26, 17, 0, 1, 60, 51, 30, 4, 22, 25, 54, 21, 56, 59, 6, 63, 57, 62, 11,
    36, 20, 34, 44, 52,
]

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36')

ADB = os.environ.get('ADB_PATH', r'E:\A DL\adb.exe')
USE_ADB = os.environ.get('BILI_USE_ADB', '1') == '1'


def http_get(url, headers=None, tag='r'):
    """走设备 curl，结果先落盘再拉回（避免 adb shell 输出过长被截断）。"""
    headers = headers or {}
    if USE_ADB and os.path.exists(ADB):
        remote = '/tmp/_bili_%s.txt' % tag
        local = os.path.join(os.environ.get('TEMP', '/tmp'), '_bili_%s_local.txt' % tag)
        # 清掉旧文件，避免读到上一次的缓存
        for f in (remote,):
            subprocess.run([ADB, 'shell', 'rm -f %s' % f], capture_output=True, timeout=20)
        if os.path.exists(local):
            os.remove(local)

        parts = ["curl -s -m 25", '-H "User-Agent: %s"' % UA]
        for k, v in headers.items():
            parts.append('-H "%s: %s"' % (k, v))
        parts.append('-o %s' % remote)
        parts.append('"%s"' % url)
        cmd = ' '.join(parts)
        subprocess.run([ADB, 'shell', cmd], capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=50)

        subprocess.run([ADB, 'pull', remote, local],
                       capture_output=True, text=True, timeout=60)
        if os.path.exists(local):
            with open(local, 'rb') as f:
                data = f.read()
            return data.decode('utf-8', 'replace')
        return ''
    import urllib.request
    req = urllib.request.Request(url, headers={'User-Agent': UA, **headers})
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.read().decode('utf-8', 'replace')


def get_wbi_keys():
    raw = http_get('https://api.bilibili.com/x/web-interface/nav', tag='nav')
    m = re.search(r'"img_url":"https://[^"]*/bfs/wbi/([0-9a-f]+)\.png"', raw)
    s = re.search(r'"sub_url":"https://[^"]*/bfs/wbi/([0-9a-f]+)\.png"', raw)
    if not (m and s):
        raise SystemExit('无法获取 wbi 密钥:\n%s' % raw[:300])
    return m.group(1), s.group(1)


def mixin_key(img_key, sub_key):
    orig = img_key + sub_key
    return ''.join(orig[i] for i in MIXIN_KEY_ENC_TAB)[:32]


def sign_wbi(params, img_key, sub_key):
    """给参数加 wts + w_rid。"""
    mk = mixin_key(img_key, sub_key)
    params = dict(params)
    params['wts'] = int(time.time())
    items = sorted(params.items())
    query = urllib.parse.urlencode(
        [(k, str(v)) for k, v in items], quote_via=urllib.parse.quote)
    params['w_rid'] = hashlib.md5((query + mk).encode()).hexdigest()
    return params


def get_view(bvid):
    """用 pagelist（约 400 字节）取必要信息。

    view 接口返回约 1MB，且内容里有未转义字符，容易解析失败；
    pagelist 足够拿到 cid / duration / dimension(含 rotate)。
    """
    raw = http_get('https://api.bilibili.com/x/player/pagelist?bvid=' + bvid, tag='pl')
    j = json.loads(raw)
    if j.get('code') != 0:
        raise SystemExit('取视频信息失败: %s' % raw[:200])
    p = j['data'][0]
    dim = p.get('dimension') or {}
    return {
        'bvid': bvid,
        'aid': 0,
        'cid': p['cid'],
        'title': p.get('part', ''),
        'duration': p.get('duration', 0),
        'pic': '',
        'width': dim.get('width'),
        'height': dim.get('height'),
        'rotate': dim.get('rotate'),
    }


def get_playurl(bvid, cid, qn=80):
    img_key, sub_key = get_wbi_keys()
    params = {
        'bvid': bvid,
        'cid': cid,
        'qn': qn,
        'fnval': 4048,     # DASH + 各种格式
        'fnver': 0,
        'fourk': 1,
        'platform': 'html5',
    }
    signed = sign_wbi(params, img_key, sub_key)
    qs = urllib.parse.urlencode(signed)
    raw = http_get('https://api.bilibili.com/x/player/playurl?' + qs,
                   headers={'Referer': 'https://www.bilibili.com/'}, tag='playurl')
    return json.loads(raw)


def pick_stream(j):
    """从 playurl 结果里挑出视频/音频直链。"""
    d = j.get('data') or {}
    out = {'code': j.get('code'), 'message': j.get('message'), 'video': None, 'audio': None}

    dash = d.get('dash')
    if dash:
        vids = dash.get('video') or []
        auds = dash.get('audio') or []

        def score_v(v):
            return (v.get('width', 0) * v.get('height', 0), v.get('bandwidth', 0))

        if vids:
            best = max(vids, key=score_v)
            out['video'] = best.get('baseUrl') or best.get('base_url')
            out['video_id'] = best.get('id')
            out['width'] = best.get('width')
            out['height'] = best.get('height')
            out['codec'] = best.get('codecs')
        if auds:
            best_a = max(auds, key=lambda a: a.get('bandwidth', 0))
            out['audio'] = best_a.get('baseUrl') or best_a.get('base_url')

    durl = d.get('durl')
    if not out['video'] and durl:
        out['video'] = durl[0].get('url')

    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('bvid')
    ap.add_argument('--qn', type=int, default=80)
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args()

    view = get_view(args.bvid)
    print('视频: %s  (%s)' % (view['title'], view['bvid']))
    print('  aid=%s cid=%s duration=%ss' % (view['aid'], view['cid'], view['duration']))

    raw = get_playurl(args.bvid, view['cid'], args.qn)
    st = pick_stream(raw)
    print('playurl code=%s message=%s' % (st['code'], st['message']))
    if st.get('video'):
        print('  视频流: %sx%s codec=%s' % (st.get('width'), st.get('height'), st.get('codec')))
        print('  url: %s' % st['video'][:140])
    if st.get('audio'):
        print('  音频流: %s' % st['audio'][:120])

    if args.json:
        result = {'view': view, 'stream': st}
        print(json.dumps(result, ensure_ascii=False, indent=2))

    return 0 if st.get('video') else 1


if __name__ == '__main__':
    sys.exit(main())
