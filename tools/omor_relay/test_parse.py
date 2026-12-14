# -*- coding: utf-8 -*-
"""parse.py 离线单测：对着 work/omor_probe/ 的真实 HTML 跑，不联网。

用法: python test_parse.py [--probe DIR]
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import parse  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROBE = os.path.join(ROOT, 'work', 'omor_probe')

if '--probe' in sys.argv:
    PROBE = sys.argv[sys.argv.index('--probe') + 1]


def load(name):
    with io.open(os.path.join(PROBE, name), encoding='utf-8', errors='replace') as f:
        return f.read()


FAILS = []


def check(cond, msg):
    if cond:
        print('  ok   %s' % msg)
    else:
        print('  FAIL %s' % msg)
        FAILS.append(msg)


def show(title):
    print('\n=== %s ===' % title)


# ------------------------------------------------------------------ 工具函数
def test_helpers():
    show('helpers')
    check(parse.abs_url('/forum/15-x/') == 'https://www.omorashi.org/forum/15-x/', 'abs_url 相对路径')
    check(parse.abs_url('https://a/b') == 'https://a/b', 'abs_url 绝对路径保留')
    check(parse.abs_url('') == '', 'abs_url 空值')
    check(parse.slug_of('https://www.omorashi.org/forum/15-omorashi-general/') == (15, 'omorashi-general'),
          'slug_of forum')
    check(parse.id_of('https://www.omorashi.org/topic/129411-foo/') == 129411, 'id_of topic')
    check(parse.text_of('<p>a&nbsp;b &amp; c</p>') == 'a b & c', 'text_of 实体与空白')
    check(parse._numbers('13.6k posts') == 13600, '_numbers 13.6k')
    check(parse._numbers('1.2m posts') == 1200000, '_numbers 1.2m')
    check(parse._numbers('632 replies') == 632, '_numbers 632')


# ------------------------------------------------------------------ 版块列表
def test_forums():
    show('parse_forums (forums.html)')
    r = parse.parse_forums(load('forums.html'))
    secs = r['sections']
    check(len(secs) >= 3, '分类数 >= 3，实得 %d' % len(secs))
    total = sum(len(s['forums']) for s in secs)
    check(total == 13, '版块总数 == 13，实得 %d' % total)

    names = [(s['title'], [f['title'] for f in s['forums']]) for s in secs]
    print('  分组:')
    for t, fs in names:
        print('    - %s: %s' % (t, ', '.join(fs)))

    fm = {}
    for s in secs:
        for f in s['forums']:
            fm[f['id']] = f
    check(119 in fm and fm[119]['title'] == 'Welcome to OmoOrg!', 'forum 119 标题正确')
    check(15 in fm and fm[15]['title'] == 'Omorashi general', 'forum 15 标题正确')
    check(fm[15]['slug'] == 'omorashi-general', 'forum 15 slug 正确')
    check(fm[15]['url'].endswith('/forum/15-omorashi-general/'), 'forum 15 URL 正确')
    check('wetting' in fm[15]['desc'].lower() or len(fm[15]['desc']) > 20,
          'forum 15 描述非空: %r' % fm[15]['desc'][:60])
    check(fm[15]['posts'] >= 1000, 'forum 15 帖数解析出 %d' % fm[15]['posts'])
    check(fm[15]['hero'].startswith('https://'), 'forum 15 hero 图 URL')
    check(fm[15]['followers'] == 57, 'forum 15 followers=57，实得 %d' % fm[15]['followers'])
    check(all(f['id'] for f in fm.values()), '所有版块都有 id')


# ------------------------------------------------------------------ 版块内话题
def test_forum():
    show('parse_forum (f15.html)')
    r = parse.parse_forum(load('f15.html'), forum_id=15, page=1)
    check(r['title'] == 'Omorashi general', '标题 == Omorashi general，实得 %r' % r['title'])
    check(r['pages'] == 543, '总页数 == 543，实得 %d' % r['pages'])
    check(len(r['topics']) == 25, '话题数 == 25，实得 %d' % len(r['topics']))

    t0 = r['topics'][0]
    print('  首条: %r' % t0['title'])
    check(t0['id'] == 129411, '首条 id=129411，实得 %d' % t0['id'])
    check('Important notice' in t0['title'], '首条标题')
    check(t0['pinned'] is True, '首条是置顶')
    check(t0['replies'] == 632, '首条 replies=632，实得 %d' % t0['replies'])
    check(t0['likes'] == 648, '首条 likes=648，实得 %d' % t0['likes'])
    check(t0['lastPostBy'] == 'Rinatro', '首条最后回复者 Rinatro，实得 %r' % t0['lastPostBy'])
    check(t0['lastPostAt'].startswith('2026-12-11'), '首条最后回复时间 %r' % t0['lastPostAt'])
    check(len(t0['url']) > 30 and '/topic/129411' in t0['url'], '首条 URL 含 /topic/129411')

    t1 = r['topics'][1]
    check(t1['id'] == 131213, '第二条 id=131213，实得 %d' % t1['id'])
    check(t1['pinned'] is False, '第二条非置顶')
    check(t1['lastPostBy'] == 'Dunney', '第二条最后回复者 Dunney，实得 %r' % t1['lastPostBy'])
    check(t1['lastPostAt'].startswith('2026-12-13'), '第二条时间 %r' % t1['lastPostAt'])

    check(all(t['id'] for t in r['topics']), '每条话题都有 id')
    check(all(t['url'].startswith('https://') for t in r['topics']), '每条话题 URL 都绝对')
    check(sum(1 for t in r['topics'] if t['replies'] > 0) >= 20, '多数话题有回复数')

    # 第 2 页
    show('parse_forum (p2.html = Omorashi artwork page 2)')
    r2 = parse.parse_forum(load('p2.html'), page=2)
    check(r2['page'] == 2, 'page 字段 == 2，实得 %d' % r2['page'])
    check(r2['title'] == 'Omorashi artwork', '标题 == Omorashi artwork，实得 %r' % r2['title'])
    check(len(r2['topics']) > 0, '第 2 页有话题 %d 条' % len(r2['topics']))
    check(r2['pages'] > 1, '第 2 页总页数 > 1，实得 %d' % r2['pages'])


# ------------------------------------------------------------------ 帖子
def test_topic_images():
    show('parse_topic (topic_img.html)')
    r = parse.parse_topic(load('topic_img.html'))
    check(r['topicId'] == 119928, 'topicId=119928，实得 %d' % r['topicId'])
    check(r['title'] == "MagiYumi's Art", '标题 %r' % r['title'])
    check(len(r['posts']) == 25, '楼层数 == 25，实得 %d' % len(r['posts']))

    imgs = [i for p in r['posts'] for i in p['images']]
    # 原文 33 个图片锚点，其中 5 个来自引用块（重复引用他人楼层），去重后 28 张
    check(len(imgs) == 28, '图片总数 == 28（去重、不含引用），实得 %d' % len(imgs))
    i0 = imgs[0]
    print('  首图: %r' % i0)
    check(i0['fileId'] == 314814, '首图 fileId=314814，实得 %d' % i0['fileId'])
    check(i0['ext'] == 'png', '首图 ext=png')
    check(i0['full'].startswith('https://www.omorashi.org/uploads/'), '首图原图 URL')
    check('.thumb.' in i0['thumb'], '首图缩略图 URL 含 .thumb.')
    check(all(i['full'].startswith('https://') for i in imgs), '全部原图 URL 绝对')

    p0 = r['posts'][0]
    check(p0['id'] == 2347946, '首楼 id=2347946，实得 %d' % p0['id'])
    check(p0['author'] == 'MagiYumi', '首楼作者 MagiYumi，实得 %r' % p0['author'])
    check(p0['authorId'] == 106703, '首楼 authorId=106703，实得 %d' % p0['authorId'])
    check(p0['group'] == 'Soaked Member', '首楼用户组 %r' % p0['group'])
    check(p0['time'].startswith('2026-01-09'), '首楼时间 %r' % p0['time'])
    check(len(p0['images']) >= 1, '首楼含图 %d 张' % len(p0['images']))
    check(len(p0['body']) < 400, '首楼纯正文不含图（长度 %d）' % len(p0['body']))
    check('Couldntevensquatdown' not in p0['body'], '正文未混入附件文件名')


def test_topic_videos():
    show('parse_topic (t_125850.html)')
    r = parse.parse_topic(load('t_125850.html'))
    check(r['topicId'] == 125850, 'topicId=125850，实得 %d' % r['topicId'])
    check(r['title'] == 'Guys peeing their swim trunks', '标题 %r' % r['title'])
    check(len(r['posts']) == 8, '楼层数 == 8，实得 %d' % len(r['posts']))

    vids = [v for p in r['posts'] for v in p['videos']]
    # 原文 21 个 <source>，其中 7 个位于引用块（重复引用），去重后 14 个
    check(len(vids) == 14, '视频总数 == 14（不含引用），实得 %d' % len(vids))
    v0 = vids[0]
    print('  首视频: %r' % v0)
    check(v0['src'].endswith('.mp4'), '首视频 src 以 .mp4 结尾')
    check(v0['name'] == '3055147.mp4', '首视频名 3055147.mp4，实得 %r' % v0['name'])
    check(v0['attach'] and v0['attach']['id'] == 331213, '首视频附件 id=331213')
    check(v0['attach']['key'] == '586e908bfae9a7838efd58f9a3615873', '首视频附件 key 正确')
    check(all(v['src'].startswith('https://') for v in vids), '全部视频 src 绝对')

    # 视频不应重复计入 files
    files = [f for p in r['posts'] for f in p['files']]
    check(not any(f['ext'] == 'mp4' for f in files), 'mp4 未被重复计入 files')

    # 视频名不应混入正文
    body = r['posts'][0]['body']
    check('.mp4' not in body, '正文未混入 .mp4 文件名')
    check('some of my favorite videos' in body, '正文保留了真实文字')

    p0 = r['posts'][0]
    check(p0['author'] == 'Moskiti', '首楼作者 Moskiti，实得 %r' % p0['author'])


def test_topic_misc():
    show('parse_topic (t_131021.html / v1.html)')
    r = parse.parse_topic(load('t_131021.html'))
    check(r['topicId'] > 0, 't_131021 topicId=%d' % r['topicId'])
    check(len(r['posts']) > 0, 't_131021 楼层 %d' % len(r['posts']))
    check(len(r['title']) > 0, 't_131021 标题 %r' % r['title'])

    r2 = parse.parse_topic(load('v1.html'))
    check(r2['topicId'] > 0, 'v1 topicId=%d' % r2['topicId'])
    check(len(r2['posts']) > 0, 'v1 楼层 %d' % len(r2['posts']))
    check('Thisvid' in r2['title'], 'v1 标题 %r' % r2['title'])


# ------------------------------------------------------------------ 搜索
def test_search():
    show('parse_search (srch1.html / srch2.html)')
    for name in ('srch1.html', 'srch2.html'):
        r = parse.parse_search(load(name))
        check(len(r['results']) == 25, '%s 结果数 == 25，实得 %d' % (name, len(r['results'])))
        r0 = r['results'][0]
        print('  %s 首条: %r' % (name, r0['title']))
        check(r0['topicId'] > 0, '%s 首条 topicId=%d' % (name, r0['topicId']))
        check(r0['url'].startswith('https://'), '%s 首条 URL 绝对' % name)
        check(len(r0['title']) > 0, '%s 首条标题非空' % name)
        check(len(r0['snippet']) > 0, '%s 首条摘要非空（%d 字符）' % (name, len(r0['snippet'])))
        check(r0['time'].startswith('20'), '%s 首条时间 %r' % (name, r0['time']))
        # 搜索结果混合 topic / files / gallery，只有帖子类才有 topicId
        check(all(x['topicId'] for x in r['results'] if '/topic/' in x['url']),
              '%s 帖子类结果都有 topicId' % name)
        check(all(x['url'] for x in r['results']), '%s 全部结果都有 URL' % name)

    r = parse.parse_search(load('srch1.html'))
    kinds = set(x['kind'] for x in r['results'])
    check('topic' in kinds, '有 kind=topic 的结果')
    check(all(x['forum'] for x in r['results'] if x['kind']), 'kind 非空时 forum 也非空')

    # 空页面（srch3.html 是 0 字节）
    r_empty = parse.parse_search(load('srch3.html'))
    check(r_empty['results'] == [], '空页面返回空结果')


# ------------------------------------------------------------------ 登录态
def test_login():
    show('detect_login / parse_csrf')
    guest = load('forums.html')
    check(parse.detect_login(guest) is False, 'forums.html 判定为游客')
    lf = load('login.html')
    csrf = parse.parse_csrf(lf)
    check(len(csrf) >= 16, 'login.html 取到 csrfKey: %r' % csrf)
    check(parse.parse_login_error(lf) == '', '正常登录页无错误文本')
    err = ('<div class="ipsMessage ipsMessage_error"><p>Your account has not been activated</p></div>')
    check('not been activated' in parse.parse_login_error(err), '能提取错误消息')


# ------------------------------------------------------------------ JSON 可序列化
def test_json():
    show('json serializable')
    payload = {
        'forums': parse.parse_forums(load('forums.html')),
        'forum': parse.parse_forum(load('f15.html'), 15, 1),
        'topic': parse.parse_topic(load('topic_img.html')),
        'search': parse.parse_search(load('srch1.html')),
    }
    s = json.dumps(payload, ensure_ascii=False, indent=1)
    check(len(s) > 5000, 'JSON 序列化成功（%d 字符）' % len(s))
    back = json.loads(s)
    check(back['forum']['topics'][0]['id'] == 129411, '反序列化后数据一致')


def main():
    print('probe dir: %s' % PROBE)
    if not os.path.isdir(PROBE):
        raise SystemExit('找不到 probe 目录: %s' % PROBE)
    for fn in (test_helpers, test_forums, test_forum, test_topic_images,
               test_topic_videos, test_topic_misc, test_search, test_login, test_json):
        try:
            fn()
        except Exception as e:
            import traceback
            traceback.print_exc()
            FAILS.append('%s 抛异常: %s' % (fn.__name__, e))

    print('\n' + '=' * 60)
    if FAILS:
        print('失败 %d 项:' % len(FAILS))
        for f in FAILS:
            print('  - %s' % f)
        return 1
    print('全部通过')
    return 0


if __name__ == '__main__':
    sys.exit(main())
