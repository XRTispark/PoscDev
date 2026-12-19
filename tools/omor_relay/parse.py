# -*- coding: utf-8 -*-
"""omorashi.org (Invision Community 4.x) HTML -> JSON 解析器。

只依赖标准库。所有函数输入为已解码的 str（UTF-8），输出为可直接 json.dumps 的 dict。

站点结构要点（均来自 work/omor_probe/ 的真实页面）：
  * 版块列表  /forums/
      <li data-categoryID='112' class='cForumRow ...'>
        <h2 class="ipsType_sectionTitle ..."><a href='.../forum/112-welcome/'>Welcome!</a></h2>
        <div class="... cForumGrid" data-forumID="119">
          <h3 class='cForumGrid__title ...'><a href=".../forum/15-.../">Omorashi general</a></h3>
          <ul class='cForumGrid__title-stats ...'><li>13.6k posts</li></ul>
          <div class='cForumGrid__description'>...<div class='ipsType_richText'>...<p>desc</p></div></div>
          <div class='cForumGrid__last ...'>...<time datetime='...'>
  * 版块内话题  /forum/<id>-<slug>/page/N/
      <li class="ipsDataItem ..." data-rowid="129411">
        <h4 class="ipsDataItem_title ..."><a href=".../topic/129411-slug/">title</a></h4>
        <ul class="ipsDataItem_stats"><li data-stattype="forums_comments">632 replies</li></ul>
        <ul class="ipsDataItem_lastPoster ..."><time datetime='...'>
  * 帖子  /topic/<id>-<slug>/page/N/
      <article  id='elComment_2347946' class='ipsBoxv cPost ...'>
        <aside class='ipsComment_author ...'> 作者 + <time>
        <div id='comment-2347946_wrap' ... data-commentID="2347946">
          <div data-role='commentContent' class='...'> 正文
            <a class="ipsAttachLink ipsAttachLink_image" data-fileext="png" data-fileid="314814"
               href="原图"><img ... data-src="缩略图"></a>
            <video class="ipsEmbeddedVideo"><source data-video-src="...mp4">
              <a class="ipsAttachLink" href="...attachment.php?id=331213&amp;key=...">name.mp4</a>
            </video>
  * 搜索  /search/?q=...&quick=1&type=forums_topic
      <li class='ipsStreamItem ...' data-role='activityItem' data-timestamp='...'>
        <h2 class='... ipsStreamItem_title ...'><a href='.../topic/x/?do=findComment...'>title</a></h2>
        <p class='... ipsStreamItem_status ...'>author posted a topic in <a>Forum</a></p>
        <div class='ipsStreamItem_snippet ...'>...</div>
"""

import html as _html
import re
import urllib.parse

BASE = 'https://www.omorashi.org'

# ---------------------------------------------------------------- 通用工具

_TAG_RE = re.compile(r'<script\b.*?</script>|<style\b.*?</style>|<[^>]+>', re.S | re.I)
_WS_RE = re.compile(r'[ \t\r\f\v]+')
_NL_RE = re.compile(r'\n{3,}')
_IMG_SUFFIXES = ('.png', '.jpg', '.jpeg', '.gif', '.webp', '.bmp', '.avif')
_VIDEO_SUFFIXES = ('.mp4', '.webm', '.mov', '.m4v', '.mkv')


def text_of(fragment):
    """去掉标签、反转义实体、压缩空白。用于标题/正文/描述。"""
    if not fragment:
        return ''
    s = _TAG_RE.sub(' ', fragment)
    s = _html.unescape(s)
    s = s.replace('\u00a0', ' ')
    s = _WS_RE.sub(' ', s)
    s = '\n'.join(line.strip() for line in s.split('\n'))
    s = _NL_RE.sub('\n\n', s)
    return s.strip()


def abs_url(u):
    """相对 URL 补全为绝对 URL；空值返回 ''。"""
    if not u:
        return ''
    u = _html.unescape(u).strip()
    if u.startswith('//'):
        return 'https:' + u
    if u.startswith('/'):
        return BASE + u
    if u.startswith('http://') or u.startswith('https://'):
        return u
    return urllib.parse.urljoin(BASE + '/', u)


def slug_of(url, kind='forum'):
    """从 .../forum/15-omorashi-general/ 里取出 (15, 'omorashi-general')。"""
    m = re.search(r'/%s/(\d+)(?:-([^/?#]+))?' % kind, url or '')
    if not m:
        return (0, '')
    return (int(m.group(1)), m.group(2) or '')


def id_of(url, kind='topic'):
    m = re.search(r'/%s/(\d+)' % kind, url or '')
    return int(m.group(1)) if m else 0


def _blocks(s, start_re, *, end_marker=None, keep_header=True):
    """按 start_re 把长 HTML 切成块。

    start_re 必须是带一个捕获组的「块开头」正则；返回 [(match, 块文本)]。
    块文本 = 起点 .. 下一个起点（或 end_marker 处）。
    """
    out = []
    matches = list(re.finditer(start_re, s))
    for i, m in enumerate(matches):
        begin = m.start() if keep_header else m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(s)
        if end_marker:
            j = s.find(end_marker, m.end())
            if j != -1 and j < end:
                end = j
        out.append((m, s[begin:end]))
    return out


def _numbers(fragment):
    """'13.6k posts' / '1.2m posts' -> int。取不到返回 0。"""
    m = re.search(r'([\d.,]+)\s*([kKmM]?)', fragment or '')
    if not m:
        return 0
    raw = m.group(1).replace(',', '')
    try:
        val = float(raw)
    except ValueError:
        return 0
    unit = m.group(2).lower()
    if unit == 'k':
        val *= 1000
    elif unit == 'm':
        val *= 1000000
    return int(round(val))


# ---------------------------------------------------------------- 版块列表

_CATEGORY_RE = re.compile(r"<li data-categoryID='(\d+)'", re.I)
_FORUM_MARK_RE = re.compile(r'data-forumID="(\d+)"', re.I)


def parse_forums(page_html):
    """解析 /forums/。返回 {'sections': [...]}，含空 section 也会保留以保持分组。"""
    sections = []
    for cm in _CATEGORY_RE.finditer(page_html):
        cat_id = int(cm.group(1))
        # 本 category 的范围：到下一个 data-categoryID 为止
        nxt = _CATEGORY_RE.search(page_html, cm.end())
        block = page_html[cm.start(): nxt.start() if nxt else len(page_html)]

        # 分类标题：h2 里有 toggle 锚点(#) 与真实链接，取 href 含 /forum/ 的那个
        cat_title, cat_slug = '', ''
        h2 = re.search(r"<h2[^>]*class=\"[^\"]*cForumTitle[^\"]*\"[^>]*>(.*?)</h2>",
                       block, re.S | re.I)
        if h2:
            for a in re.finditer(r"<a[^>]+href=['\"]([^'\"]+)['\"][^>]*>(.*?)</a>",
                                 h2.group(1), re.S | re.I):
                if '/forum/' in a.group(1):
                    cat_title = text_of(a.group(2))
                    cat_slug = slug_of(a.group(1))[1]
                    break
            if not cat_title:
                cat_title = text_of(h2.group(1))

        forums = []
        marks = list(_FORUM_MARK_RE.finditer(block))
        for i, fm in enumerate(marks):
            end = marks[i + 1].start() if i + 1 < len(marks) else len(block)
            fb = block[fm.start():end]
            fid = int(fm.group(1))

            href, title, desc, hero = '', '', '', ''
            tm = re.search(r"<h3[^>]*class=['\"][^'\"]*cForumGrid__title[^'\"]*['\"][^>]*>(.*?)</h3>",
                           fb, re.S | re.I)
            if tm:
                ah = re.search(r"<a[^>]+href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>",
                               tm.group(1), re.S | re.I)
                if ah:
                    href = abs_url(ah.group(1))
                    title = text_of(ah.group(2))
            if not title:
                # 退化：hero 的 aria-label
                al = re.search(r"aria-label=['\"]([^'\"]+)['\"]", fb)
                title = text_of(al.group(1)) if al else ''

            dm = re.search(r"<div[^>]*class=['\"][^'\"]*cForumGrid__description[^'\"]*['\"][^>]*>(.*?)</div>\s*</div>",
                           fb, re.S | re.I)
            if dm:
                desc = text_of(dm.group(1))
            else:
                rm = re.search(r"<div[^>]*class=['\"][^'\"]*ipsType_richText[^'\"]*['\"][^>]*>(.*?)</div>",
                               fb, re.S | re.I)
                desc = text_of(rm.group(1)) if rm else ''

            hm = re.search(r"background-image:\s*url\(['\"]?([^'\")]+)", fb, re.I)
            if hm:
                hero = abs_url(hm.group(1))

            posts = 0
            stat = re.search(r"<ul[^>]*class=['\"][^'\"]*cForumGrid__title-stats[^'\"]*['\"][^>]*>(.*?)</ul>",
                             fb, re.S | re.I)
            if stat:
                pm = re.search(r"([\d.,]+[kKmM]?)\s*posts", text_of(stat.group(1)), re.I)
                if pm:
                    posts = _numbers(pm.group(0))

            followers = 0
            fl = re.search(r"([\d.,]+[kKmM]?)\s*followers", text_of(fb), re.I)
            if fl:
                followers = _numbers(fl.group(0))

            last_at, last_by = '', ''
            lm = re.search(r"<div[^>]*class=['\"][^'\"]*cForumGrid__last[^'\"]*['\"][^>]*>(.*)$",
                           fb, re.S | re.I)
            if lm:
                lt = re.search(r"<time[^>]*datetime=['\"]([^'\"]+)['\"]", lm.group(1), re.I)
                if lt:
                    last_at = lt.group(1)
                la = re.search(r"/profile/\d+-([^/'\"]+)/", lm.group(1))
                if la:
                    last_by = la.group(1)

            # 子版块（若主题带 subforums 区块）
            subs = []
            for sm in re.finditer(r"href=['\"](https://www\.omorashi\.org/forum/(\d+)-[^'\"]+)['\"]",
                                  fb):
                sid = int(sm.group(2))
                if sid != fid and all(x['id'] != sid for x in subs):
                    subs.append({'id': sid, 'title': '', 'slug': slug_of(sm.group(1))[1]})

            fid2, slug = slug_of(href)
            forums.append({
                'id': fid,
                'title': title,
                'slug': slug,
                'url': href or ('%s/forum/%d/' % (BASE, fid)),
                'desc': desc,
                'hero': hero,
                'posts': posts,
                'followers': followers,
                'lastPostAt': last_at,
                'lastPostBy': last_by,
                'subforums': subs[:8],
            })

        if forums or cat_title:
            sections.append({
                'id': cat_id,
                'title': cat_title or ('Category %d' % cat_id),
                'slug': cat_slug,
                'forums': forums,
            })
    return {'sections': sections}


# ---------------------------------------------------------------- 版块内话题列表

_TOPIC_ROW_RE = re.compile(r'<li class="ipsDataItem[^"]*"\s+data-rowid="(\d+)"', re.I)


def parse_forum(page_html, forum_id=0, page=1):
    """解析版块页。返回 {'title','forumId','page','pages','topics':[...]}。"""
    title = ''
    h1 = re.search(r"<h1[^>]*class=['\"][^'\"]*ipsType_pageTitle[^'\"]*['\"][^>]*>(.*?)</h1>",
                   page_html, re.S | re.I)
    if h1:
        title = text_of(h1.group(1))
    if not title:
        t = re.search(r'<title>([^<]*)</title>', page_html, re.I)
        title = text_of(t.group(1)).split(' - ')[0] if t else ''

    pages = _page_count(page_html)

    topics = []
    for m, blk in _blocks(page_html, _TOPIC_ROW_RE, end_marker='</ol>'):
        tid = int(m.group(1))
        tout = {
            'id': tid,
            'title': '',
            'slug': '',
            'url': '',
            'author': '',
            'replies': 0,
            'views': 0,
            'likes': 0,
            'pinned': False,
            'locked': False,
            'startedAt': '',
            'lastPostAt': '',
            'lastPostBy': '',
            'preview': '',
        }

        # 标题：h4 内第一个 /topic/ 链接
        hm = re.search(r"<h4[^>]*class=['\"][^'\"]*ipsDataItem_title[^'\"]*['\"][^>]*>(.*?)</h4>",
                       blk, re.S | re.I)
        scope = hm.group(1) if hm else blk
        ah = None
        for a in re.finditer(r"<a[^>]+href=[\"']([^\"']*?/topic/\d+[^\"']*)[\"'][^>]*>(.*?)</a>",
                             scope, re.S | re.I):
            ah = a
            break
        if ah:
            tout['url'] = abs_url(ah.group(1))
            tout['title'] = text_of(ah.group(2))
            tout['id'] = id_of(tout['url']) or tid
            tout['slug'] = _topic_slug(tout['url'])
        if not tout['url']:
            tout['url'] = '%s/topic/%d/' % (BASE, tid)

        head = blk[:1200]
        tout['pinned'] = bool(re.search(r'title=["\']Pinned["\']|ipsBadge_positive[^>]*>\s*<i[^>]*fa-thumb-tack',
                                        head, re.I))
        tout['locked'] = bool(re.search(r'title=["\']Locked["\']|fa-lock', head, re.I))

        sm = re.search(r"<ul[^>]*class=['\"][^'\"]*ipsDataItem_stats[^'\"]*['\"][^>]*>(.*?)</ul>",
                       blk, re.S | re.I)
        if sm:
            stats_html = sm.group(1)
            if re.search(r'data-stattype=["\']forums_comments["\']', stats_html, re.I):
                tout['replies'] = _numbers(text_of(stats_html))
            else:
                tout['replies'] = _numbers(text_of(stats_html))
            rep = re.search(r'ipsRepBadge[^>]*>\s*<i[^>]*></i>\s*([\d.,]+[kKmM]?)', stats_html, re.I)
            if rep:
                tout['likes'] = _numbers(rep.group(1))
            vw = re.search(r'([\d.,]+[kKmM]?)\s*views', text_of(stats_html), re.I)
            if vw:
                tout['views'] = _numbers(vw.group(1))

        # 最后回复者 + 时间
        lp = re.search(r"<ul[^>]*class=['\"][^'\"]*ipsDataItem_lastPoster[^'\"]*['\"][^>]*>(.*?)</ul>",
                       blk, re.S | re.I)
        if lp:
            lt = re.search(r"<time[^>]*datetime=['\"]([^'\"]+)['\"]", lp.group(1), re.I)
            if lt:
                tout['lastPostAt'] = lt.group(1)
            la = re.search(r"class=['\"][^'\"]*ipsType_break[^'\"]*['\"][^>]*>\s*([^<]{1,60})<",
                           lp.group(1))
            if la:
                tout['lastPostBy'] = text_of(la.group(1))
            else:
                la = re.search(r"/profile/\d+-([^/'\"]+)/", lp.group(1))
                if la:
                    tout['lastPostBy'] = la.group(1)
        else:
            lt = re.search(r"<time[^>]*datetime=['\"]([^'\"]+)['\"]", blk, re.I)
            if lt:
                tout['lastPostAt'] = lt.group(1)

        # 楼主 / 发起时间：标题区块之后、stats 之前常带作者链接
        au = re.search(r"/profile/(\d+)-([^/'\"]+)/", blk)
        if au:
            tout['author'] = au.group(2)
        st = re.search(r"<time[^>]*datetime=['\"]([^'\"]+)['\"]", blk, re.I)
        if st:
            tout['startedAt'] = st.group(1)

        # 预览片段（部分主题开启）
        pv = re.search(r"ipsDataItem_postPreview[^>]*>(.*?)</div>", blk, re.S | re.I)
        if pv:
            tout['preview'] = text_of(pv.group(1))[:300]

        # 未读/新帖标记
        tout['unread'] = 'ipsDataItem_new' in blk or 'ipsDataItem_unread' in blk
        topics.append(tout)

    return {
        'title': title,
        'forumId': forum_id,
        'page': page,
        'pages': pages,
        'topics': topics,
    }


def _topic_slug(url):
    m = re.search(r'/topic/\d+-([^/?#]+)', url or '')
    return m.group(1) if m else ''


def _page_count(page_html):
    """从分页条里取总页数。

    顺序：data-ipsPagination-pages / data-pages（搜索页只有这个）→
    'Page 1 of 543' → rel=last 的 /page/N/ → input max。
    """
    m = (re.search(r"data-ipsPagination-pages=['\"](\d+)['\"]", page_html)
         or re.search(r"data-pages=['\"](\d+)['\"]", page_html)
         or re.search(r"data-ipsPagination-pageCount=['\"](\d+)['\"]", page_html))
    if m:
        return int(m.group(1))
    m = re.search(r'Page\s+(\d+)\s+of\s+(\d+)', page_html)
    if m:
        return int(m.group(2))
    m = re.search(r"rel=[\"']last[\"'][^>]*href=[\"'][^\"']*?/page/(\d+)/", page_html, re.I)
    if m:
        return int(m.group(1))
    m = re.search(r"href=[\"'][^\"']*?/page/(\d+)/[^\"']*[\"'][^>]*rel=[\"']last[\"']", page_html, re.I)
    if m:
        return int(m.group(1))
    # 兜底：max input max='543'
    m = re.search(r"name=['\"]page['\"][^>]*max=['\"](\d+)['\"]", page_html)
    if m:
        return int(m.group(1))
    m = re.search(r"max=['\"](\d+)['\"][^>]*name=['\"]page['\"]", page_html)
    if m:
        return int(m.group(1))
    return 1


def _page_now(page_html, default=1):
    m = re.search(r'Page\s+(\d+)\s+of\s+\d+', page_html)
    if m:
        return int(m.group(1))
    return default


# ---------------------------------------------------------------- 帖子正文

_POST_RE = re.compile(r"<article\s+id='elComment_(\d+)'", re.I)
_ATTACH_IMG_RE = re.compile(
    r'<a[^>]*class="ipsAttachLink ipsAttachLink_image"[^>]*>(.*?)</a>', re.S | re.I)
_SRC_RE = re.compile(r'<source[^>]*data-video-src="([^"]+)"', re.I)
_ATTACH_LINK_RE = re.compile(
    r'<a[^>]*class="ipsAttachLink"[^>]*href="([^"]*attachment\.php[^"]*)"[^>]*>(.*?)</a>', re.S | re.I)


def parse_topic(page_html, topic_id=0, page=1):
    """解析帖子页。返回 {'title','topicId','page','pages','posts':[...]}。"""
    title = ''
    h1 = re.search(r"<h1[^>]*class=['\"][^'\"]*ipsType_pageTitle[^'\"]*['\"][^>]*>(.*?)</h1>",
                   page_html, re.S | re.I)
    if h1:
        # 标题在最后一个 <span> 里，前面可能还有标签图
        spans = re.findall(r'<span[^>]*>(.*?)</span>', h1.group(1), re.S | re.I)
        cand = [text_of(x) for x in spans]
        cand = [c for c in cand if c and not c.startswith('http')]
        title = cand[-1] if cand else text_of(h1.group(1))
    if not title:
        t = re.search(r'<title>([^<]*)</title>', page_html, re.I)
        title = text_of(t.group(1)).split(' - ')[0] if t else ''

    canonical = ''
    cm = re.search(r'rel="canonical"\s+href="([^"]+)"', page_html, re.I)
    if cm:
        canonical = cm.group(1)
    if not topic_id:
        topic_id = id_of(canonical or '')

    pages = _page_count(page_html)
    page = _page_now(page_html, page) if pages > 1 else page

    # 作者信息在 <aside> 里；先按 article 切块，再逐块取
    posts = []
    for m, blk in _blocks(page_html, _POST_RE, end_marker='</article>'):
        pid = int(m.group(1))
        post = {
            'id': pid,
            'author': '',
            'authorId': 0,
            'group': '',
            'time': '',
            'timeText': '',
            'body': '',
            'quoted': '',
            'images': [],
            'videos': [],
            'files': [],
        }

        au = re.search(r"<aside[^>]*class=['\"][^'\"]*cAuthorPane[^'\"]*['\"][^>]*>(.*?)</aside>",
                       blk, re.S | re.I)
        scope = au.group(1) if au else blk
        am = re.search(r"/profile/(\d+)-([^/'\"]+)/", scope)
        if am:
            post['authorId'] = int(am.group(1))
            post['author'] = am.group(2)
        nm = re.search(r"cAuthorPane_author[^>]*>(.*?)</h3>", scope, re.S | re.I)
        if nm:
            named = text_of(nm.group(1))
            if named:
                post['author'] = named.split('\n')[0].strip()
        gm = re.search(r"<li[^>]*data-role=['\"]group['\"][^>]*>(.*?)</li>", scope, re.S | re.I)
        if gm:
            post['group'] = text_of(gm.group(1))

        tm = re.search(r"<time[^>]*datetime=['\"]([^'\"]+)['\"][^>]*title=['\"]([^'\"]*)['\"]",
                       blk, re.I)
        if tm:
            post['time'] = tm.group(1)
            post['timeText'] = text_of(tm.group(2))
        else:
            tm = re.search(r"<time[^>]*datetime=['\"]([^'\"]+)['\"]", blk, re.I)
            if tm:
                post['time'] = tm.group(1)

        # 正文容器：从 data-role='commentContent' 到 footer
        ci = blk.find("data-role='commentContent'")
        if ci == -1:
            post['body'] = text_of(blk)[:800]
            posts.append(post)
            continue
        tail = blk[ci:]
        # 正文真正的结束边界是 ipsItemControls（含编辑提示 / 反应区之前）
        for stop in ("<div class='ipsItemControls'", '<div class="ipsItemControls"',
                     "ipsComment_footer", 'ipsComment_bottom'):
            j = tail.find(stop)
            if j != -1:
                tail = tail[:j]
                break
        # 去掉开头的标签残留
        gt = tail.find('>')
        content = tail[gt + 1:] if gt != -1 else tail
        # 剔除编辑提示（data-excludequote）
        content = re.sub(r"<span[^>]*data-excludequote[^>]*>.*?</span>", ' ', content,
                         flags=re.S | re.I)
        # 引用块：先摘出引用文本，再整段删掉（引用块里的附件是重复的）
        qm = re.search(r"<blockquote[^>]*>(.*?)</blockquote>", content, re.S | re.I)
        if qm:
            post['quoted'] = text_of(qm.group(1))[:400]
        content = re.sub(r'<blockquote\b.*?</blockquote>', ' ', content, flags=re.S | re.I)
        content = re.sub(r'<div[^>]*class="[^"]*ipsQuote[^"]*"[^>]*>.*?</div>', ' ', content,
                         flags=re.S | re.I)

        # 图片
        for img_link in _ATTACH_IMG_RE.finditer(content):
            frag = img_link.group(1)
            href = re.search(r'href="([^"]+)"', img_link.group(0))
            thumb = re.search(r'data-src="([^"]+)"', frag)
            fileid = re.search(r'data-fileid="(\d+)"', img_link.group(0)) or \
                re.search(r'data-fileid="(\d+)"', frag)
            ext = re.search(r'data-fileext="([^"]+)"', img_link.group(0)) or \
                re.search(r'data-fileext="([^"]+)"', frag)
            full = abs_url(href.group(1)) if href else ''
            if not full:
                continue
            post['images'].append({
                'fileId': int(fileid.group(1)) if fileid else 0,
                'ext': (ext.group(1) if ext else '').lower(),
                'thumb': abs_url(thumb.group(1)) if thumb else full,
                'full': full,
            })

        # 视频
        for sv in _SRC_RE.finditer(content):
            src = abs_url(sv.group(1))
            name, attach = '', None
            # 紧跟的 <a class="ipsAttachLink" ...attachment.php?id=&key=..>name</a>
            nxt = content[sv.end(): sv.end() + 1500]
            al = _ATTACH_LINK_RE.search(nxt)
            if al:
                name = text_of(al.group(2))
                q = urllib.parse.parse_qs(urllib.parse.urlparse(_html.unescape(al.group(1))).query)
                attach = {
                    'id': int(q.get('id', ['0'])[0] or 0),
                    'key': q.get('key', [''])[0],
                }
            post['videos'].append({
                'fileId': (re.search(r'data-fileid="(\d+)"', content[sv.end(): sv.end() + 1500]) or [None, 0])[1]
                if re.search(r'data-fileid="(\d+)"', content[sv.end(): sv.end() + 1500]) else 0,
                'ext': 'mp4',
                'name': name or (src.rsplit('/', 1)[-1] if src else ''),
                'src': src,
                'attach': attach,
            })

        # 其它附件（非图片、非视频）
        for al in _ATTACH_LINK_RE.finditer(content):
            href = _html.unescape(al.group(1))
            nm = text_of(al.group(2))
            # 扩展名一律取 data-fileext，文件名文本里可能混入 "1.21 MB · 0 downloads"
            fe = re.search(r'data-fileext="([^"]+)"', al.group(0), re.I)
            ext = (fe.group(1) if fe else '').lower()
            if not ext and '.' in nm:
                ext = nm.rsplit('.', 1)[-1].lower()
            if ext and not ext.startswith('.'):
                ext = '.' + ext
            if ext in _IMG_SUFFIXES:
                continue
            if ext in _VIDEO_SUFFIXES:
                continue  # 已由 videos 收集
            q = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
            post['files'].append({
                'name': nm or 'attachment',
                'ext': ext,
                'url': abs_url(href),
                'attach': {'id': int(q.get('id', ['0'])[0] or 0), 'key': q.get('key', [''])[0]},
                'sizeText': _size_near(content, al.end()),
            })

        # 引用块
        qm = re.search(r"<blockquote[^>]*>(.*?)</blockquote>", content, re.S | re.I)
        if qm:
            post['quoted'] = text_of(qm.group(1))[:400]

        # 正文纯文本：去掉图片/视频/附件块后取文字
        plain = _ATTACH_IMG_RE.sub(' ', content)
        plain = re.sub(r'<video\b.*?</video>', ' ', plain, flags=re.S | re.I)
        plain = re.sub(r'<blockquote\b.*?</blockquote>', ' ', plain, flags=re.S | re.I)
        plain = re.sub(r'<div[^>]*class=["\'][^"\']*ipsQuote[^"\']*["\'][^>]*>.*?</div>', ' ',
                       plain, flags=re.S | re.I)
        post['body'] = text_of(plain)

        posts.append(post)

    return {
        'title': title,
        'topicId': topic_id,
        'page': page,
        'pages': pages,
        'posts': [p for p in posts if p['id']],
    }


def _size_near(html_text, idx):
    """附件旁常有 '(1.2 MB, 1234 downloads)' 或 '1.2MB'。"""
    win = html_text[max(0, idx - 200): idx + 400]
    m = re.search(r'([\d.]+)\s*(bytes|B|KB|MB|GB)', _html.unescape(text_of(win)), re.I)
    return m.group(0).strip() if m else ''


# ---------------------------------------------------------------- 搜索

_STREAM_ITEM_RE = re.compile(r"<li class='ipsStreamItem[^']*'[^>]*data-role='activityItem'", re.I)
_STREAM_ITEM_RE2 = re.compile(r'<li class="ipsStreamItem[^"]*"[^>]*data-role="activityItem"', re.I)


def parse_search(page_html, page=1):
    """解析搜索结果页。返回 {'count','page','pages','results':[...]}。"""
    rx = _STREAM_ITEM_RE if _STREAM_ITEM_RE.search(page_html) else _STREAM_ITEM_RE2
    results = []
    matches = list(rx.finditer(page_html))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(page_html)
        blk = page_html[m.start():end]
        # 块边界已由下一个 activityItem 起点确定；不能再按第一个 </li> 截断
        # （内部有嵌套 <li>，会截掉标题之后的字段）

        item = {
            'topicId': 0,
            'title': '',
            'url': '',
            'author': '',
            'forum': '',
            'kind': '',
            'snippet': '',
            'time': '',
            'replies': 0,
            'images': 0,
            'videos': 0,
        }

        tm = re.search(r"<h2[^>]*class='[^']*ipsStreamItem_title[^']*'[^>]*>(.*?)</h2>",
                       blk, re.S | re.I)
        scope = tm.group(1) if tm else blk
        # h2 里第一个 <a> 常是 tag 图标（/tags/xxx/），真正的标题链接在其后；
        # 结果类型可能是 topic / files / gallery，统一取最后一个含文字的锚点。
        ah = None
        for a in re.finditer(r"<a[^>]+href='([^']+)'[^>]*>(.*?)</a>", scope, re.S | re.I):
            href = _html.unescape(a.group(1))
            if '/tags/' in href:
                continue
            if not text_of(a.group(2)):
                continue
            ah = a
        if not ah:
            for a in re.finditer(r"<a[^>]+href='([^']+)'[^>]*>(.*?)</a>", blk, re.S | re.I):
                href = _html.unescape(a.group(1))
                if '/tags/' in href or not text_of(a.group(2)):
                    continue
                ah = a
        if ah:
            href = _html.unescape(ah.group(1))
            item['url'] = abs_url(href)
            item['title'] = text_of(ah.group(2))
            item['topicId'] = id_of(item['url'])
            # 结果类型先按 URL 兜底，稍后 status 文本可覆盖成更精确的 topic/post
            if '/topic/' in href:
                item['kind'] = 'topic'
            elif '/files/file/' in href:
                item['kind'] = 'file'
            elif '/gallery/' in href:
                item['kind'] = 'gallery'
            elif '/profile/' in href:
                item['kind'] = 'profile'
            else:
                item['kind'] = 'other'
        if not item['title']:
            continue

        st = re.search(r"<p[^>]*class='[^']*ipsStreamItem_status[^']*'[^>]*>(.*?)</p>",
                       blk, re.S | re.I)
        if st:
            stxt = text_of(st.group(1))
            fa = re.search(r"posted a topic in\s+(.*)$", stxt, re.I)
            fp = re.search(r"posted a post in\s+(.*)$", stxt, re.I)
            if fa:
                item['kind'] = 'topic'
                item['forum'] = fa.group(1).strip()
            elif fp:
                item['kind'] = 'post'
                item['forum'] = fp.group(1).strip()
            item['author'] = stxt.split(' posted')[0].strip()

        sn = re.search(r"<div class='ipsStreamItem_snippet[^']*'[^>]*>(.*?)</div>\s*</div>",
                       blk, re.S | re.I)
        if sn:
            item['snippet'] = text_of(sn.group(1))[:400]

        tm2 = re.search(r"<time[^>]*datetime='([^']+)'", blk, re.I)
        if tm2:
            item['time'] = tm2.group(1)

        rp = re.search(r'([\d.,]+[kKmM]?)\s*repl', text_of(blk), re.I)
        if rp:
            item['replies'] = _numbers(rp.group(1))

        item['images'] = len(re.findall(r'ipsAttachLink_image|data-fileext="(?:png|jpg|jpeg|gif|webp)"',
                                        blk, re.I))
        item['videos'] = len(re.findall(r'data-video-src=|<video\b', blk, re.I))
        results.append(item)

    count = 0
    # 搜索页的结果总数出现在 "Showing results for ... " 附近或 "5,000 results"
    cm = re.search(r'([\d,]+)\s*results?\b', text_of(page_html[:20000]), re.I)
    if cm:
        count = _numbers(cm.group(1))
    if not count:
        cm = re.search(r'([\d,]{1,12})\+?\s*results?', text_of(page_html), re.I)
        if cm:
            count = _numbers(cm.group(1))
    return {
        'count': count,
        'page': page,
        'pages': _page_count(page_html),
        'results': results,
    }


# ---------------------------------------------------------------- 登录态判定

def detect_login(page_html):
    """判断当前 HTML 是登录态还是游客态。

    登录后页面会有 用户名 / Sign Out / 通知铃铛；游客有 'Existing user? Sign In'。
    """
    has_signin = bool(re.search(r'Existing user\?\s*Sign In|>\s*Sign In\s*<', page_html, re.I))
    has_signout = bool(re.search(r'Sign Out|>Sign out<|do=signout', page_html, re.I))
    has_csrf = bool(re.search(r'csrfKey', page_html, re.I))
    if has_signout and not has_signin:
        return True
    if has_signin:
        return False
    return has_signout


def parse_csrf(page_html):
    """从页面里取 csrfKey，登录 POST 需要。

    兼容：JS 变量 `csrfKey: "..."`、隐藏域 `name="csrfKey" value="..."`。
    """
    m = re.search(r"csrfKey['\"]?\s*[:=]\s*['\"]([0-9a-f]{16,})['\"]", page_html, re.I)
    if m:
        return m.group(1)
    m = re.search(r'"csrfKey":"([0-9a-f]{16,})"', page_html, re.I)
    if m:
        return m.group(1)
    m = re.search(r'name=["\']csrfKey["\'][^>]*value=["\']([0-9a-f]{16,})["\']', page_html, re.I)
    if m:
        return m.group(1)
    m = re.search(r'value=["\']([0-9a-f]{16,})["\'][^>]*name=["\']csrfKey["\']', page_html, re.I)
    if m:
        return m.group(1)
    return ''


def parse_login_error(page_html):
    """登录失败时 IPS 会渲染错误文本。"""
    m = re.search(r"<div[^>]*class=['\"][^'\"]*ipsMessage_error[^'\"]*['\"][^>]*>(.*?)</div>",
                  page_html, re.S | re.I)
    if m:
        return text_of(m.group(1))
    m = re.search(r"<p[^>]*class=['\"][^'\"]*ipsType_warning[^'\"]*['\"][^>]*>(.*?)</p>",
                  page_html, re.S | re.I)
    return text_of(m.group(1)) if m else ''
