# -*- coding: utf-8 -*-
"""带 cf_clearance 的 HTTP 客户端：唯一的「过 CF」出口。

所有对 omorashi.org 的真实请求都从这里走，上层（relay.py）只见干净结果。

错误分类（relay 要按此回给设备）：
  ChallengeError  -> CF 挑战失效（cf_expired）
  LoginRequired   -> 需要登录（login_required）
  NotFound        -> 404
  FetchTimeout    -> 超时
"""
import gzip
import io
import re
import socket
import urllib.error
import urllib.parse
import urllib.request

import cookies
import parse

BASE = 'https://www.omorashi.org'

DEFAULT_TIMEOUT = 30
ACCEPT_HTML = 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8'
ACCEPT_LANG = 'en-US,en;q=0.9'

# 只允许站内 https 的这几个前缀，防 SSRF
ALLOW_HOST = 'www.omorashi.org'
ALLOW_PREFIXES = ('/uploads/', '/applications/core/interface/file/attachment.php',
                  '/monthly_', '/profile/', '/topic/', '/forum/', '/forums/', '/search/',
                  '/login/', '/gallery/', '/files/')


class FetchError(RuntimeError):
    error = 'fetch_error'
    message = ''

    def __init__(self, message='', status=0):
        RuntimeError.__init__(self, message or self.error)
        self.message = message or type(self).message or self.error
        self.status = status


class ChallengeError(FetchError):
    error = 'cf_expired'
    message = 'Cloudflare 挑战失败或 cf_clearance 已过期'


class LoginRequired(FetchError):
    error = 'login_required'
    message = '该内容需要登录'


class NotFound(FetchError):
    error = 'not_found'
    message = '页面不存在'


class FetchTimeout(FetchError):
    error = 'timeout'
    message = '请求超时'


# ------------------------------------------------------------------ 白名单

def check_url(url):
    """校验要代理的绝对 URL，返回规范化后的 url。"""
    if not url:
        raise FetchError('缺少 url 参数', status=400)
    p = urllib.parse.urlsplit(url.strip())
    if p.scheme.lower() != 'https':
        raise FetchError('只允许 https', status=400)
    host = (p.hostname or '').lower()
    if host != ALLOW_HOST:
        raise FetchError('不允许的域名: %s' % host, status=400)
    path = p.path or '/'
    if not any(path.startswith(pre) for pre in ALLOW_PREFIXES):
        raise FetchError('不允许的路径: %s' % path, status=400)
    return url.strip()


def abs_url(u):
    """站内相对链接补全。"""
    if not u:
        return ''
    if u.startswith('//'):
        return 'https:' + u
    if u.startswith('/'):
        return BASE + u
    return u


# ------------------------------------------------------------------ 请求

def _opener():
    return urllib.request.build_opener()


def _looks_like_challenge(body, headers):
    """判断响应是不是 CF 挑战页。"""
    if (headers.get('cf-mitigated') or '').lower() == 'challenge':
        return True
    head = body[:6000] if isinstance(body, bytes) else body[:6000].encode('utf-8', 'replace')
    text = head.decode('utf-8', 'replace')
    return ('__cf_chl_opt' in text or 'challenge-platform' in text
            or 'Security check required' in text or 'Just a moment...' in text)


def _looks_like_login_required(body, headers):
    if (headers.get('x-ips-loggedin') or '') == '0':
        text = body.decode('utf-8', 'replace') if isinstance(body, bytes) else body
        if 'do not have permission' in text or 'Sign In' in text:
            return True
    text = body.decode('utf-8', 'replace') if isinstance(body, bytes) else body
    return 'Sorry, you do not have permission for that!' in text


def raw(url, *, binary=False, byte_range=None, referer=None, timeout=DEFAULT_TIMEOUT,
        allow_retry=True, extra_headers=None):
    """发起一次请求，返回 (status, headers_dict, body_bytes|str, final_url)。

    403 会自动刷新一次 cf_clearance 再重试（allow_retry）。
    """
    data = cookies.load()
    if not data['cookies'].get('cf_clearance'):
        data = cookies.ensure()

    headers = {
        'User-Agent': data['ua'] or 'Mozilla/5.0',
        'Cookie': cookies.cookie_header(data['cookies']),
        'Accept': ACCEPT_HTML if not binary else '*/*',
        'Accept-Language': ACCEPT_LANG,
        'Accept-Encoding': 'gzip',
    }
    if referer:
        headers['Referer'] = referer
    if byte_range:
        headers['Range'] = byte_range
    if extra_headers:
        headers.update(extra_headers)

    req = urllib.request.Request(url, headers=headers)
    try:
        resp = _opener().open(req, timeout=timeout)
        status = resp.getcode()
        hdrs = {k.lower(): v for k, v in resp.headers.items()}
        body = resp.read()
        final = resp.geturl()
    except urllib.error.HTTPError as e:
        status = e.code
        hdrs = {k.lower(): v for k, v in (e.headers or {}).items()}
        try:
            body = e.read()
        except Exception:
            body = b''
        final = url
    except socket.timeout:
        raise FetchTimeout('请求 %s 超时' % url[-60:])
    except urllib.error.URLError as e:
        if isinstance(getattr(e, 'reason', None), socket.timeout):
            raise FetchTimeout('请求 %s 超时' % url[-60:])
        raise FetchError('网络错误: %s' % getattr(e, 'reason', e))

    if hdrs.get('content-encoding') == 'gzip' and body[:2] == b'\x1f\x8b':
        try:
            body = gzip.decompress(body)
        except Exception:
            pass

    if status == 403 and _looks_like_challenge(body, hdrs):
        if allow_retry:
            cookies.ensure(force=True)
            return raw(url, binary=binary, byte_range=byte_range, referer=referer,
                       timeout=timeout, allow_retry=False, extra_headers=extra_headers)
        raise ChallengeError()
    if status == 403:
        if _looks_like_login_required(body, hdrs):
            raise LoginRequired()
        if allow_retry and _looks_like_challenge(body, hdrs):
            cookies.ensure(force=True)
            return raw(url, binary=binary, byte_range=byte_range, referer=referer,
                       timeout=timeout, allow_retry=False, extra_headers=extra_headers)
        raise FetchError('403 禁止访问', status=403)
    if status == 404:
        raise NotFound()
    if status >= 400:
        raise FetchError('HTTP %d' % status, status=status)

    if binary:
        return status, hdrs, body, final
    return status, hdrs, body.decode('utf-8', 'replace'), final


def get_html(url, **kw):
    return raw(url, binary=False, **kw)


def get_bytes(url, byte_range=None, **kw):
    st, hdrs, body, final = raw(url, binary=True, byte_range=byte_range, **kw)
    return st, hdrs, body


# ------------------------------------------------------------------ 站点操作

def status():
    """健康检查：CF 是否有效、是否登录、登录用户名。"""
    out = {'cfOk': False, 'loggedIn': False, 'user': '', 'detail': ''}
    try:
        html = get_html(BASE + '/forums/')[2]
    except ChallengeError:
        out['detail'] = 'cf_expired'
        return out
    except FetchError as e:
        out['detail'] = e.error
        return out
    out['cfOk'] = 'cForumGrid' in html
    logged = parse.detect_login(html)
    out['loggedIn'] = logged
    if logged:
        m = re.search(r'/profile/\d+-([\w.-]+)/"[^>]*>\s*([^<]{1,40})</a>', html)
        if m:
            out['user'] = m.group(2).strip() or m.group(1)
    return out


def get_forums():
    html = get_html(BASE + '/forums/')[2]
    return parse.parse_forums(html)


def forum_url(forum_id, slug='', page=1):
    base = '%s/forum/%d-%s/' % (BASE, forum_id, slug or 'x')
    if page > 1:
        base += 'page/%d/' % page
    return base


def get_forum(forum_id, slug='', page=1):
    """板块页。先用传入 slug；404 时回退为不带 slug 的 /forum/<id>/ 由站点跳转。"""
    page = max(1, int(page or 1))
    try:
        html = get_html(forum_url(forum_id, slug, page))[2]
    except NotFound:
        # 站点对 /forum/<id>/ 会 301 到带 slug 的地址
        url = '%s/forum/%d/' % (BASE, forum_id)
        if page > 1:
            url += 'page/%d/' % page
        html = get_html(url)[2]
    return parse.parse_forum(html, forum_id, page)


def get_topic(topic_id, slug='', page=1):
    """帖子页。slug 缺失时用 /topic/<id>-x/；两者都可能 404，最后回退 search。"""
    page = max(1, int(page or 1))
    candidates = []
    if slug:
        candidates.append('%s/topic/%d-%s/' % (BASE, topic_id, slug))
    candidates.append('%s/topic/%d-x/' % (BASE, topic_id))
    last_err = None
    for base in candidates:
        url = base + ('page/%d/' % page if page > 1 else '')
        try:
            html = get_html(url, referer=BASE + '/forums/')[2]
            return parse.parse_topic(html, topic_id, page)
        except NotFound as e:
            last_err = e
            continue
    raise last_err or NotFound()


def get_search(q, kind='forums_topic', page=1):
    page = max(1, int(page or 1))
    qs = urllib.parse.urlencode({'q': q, 'quick': 1, 'type': kind})
    url = '%s/search/?%s' % (BASE, qs)
    if page > 1:
        url += '&page=%d' % page
    html = get_html(url)[2]
    return parse.parse_search(html, page)


def login(auth, password):
    """表单登录。成功后把会话 cookie 写进缓存。返回 status()。"""
    html = get_html(BASE + '/login/')[2]
    csrf = parse.parse_csrf(html)
    if not csrf:
        raise FetchError('登录页没有 csrfKey')

    data = cookies.load()
    payload = urllib.parse.urlencode({
        'csrfKey': csrf,
        'auth': auth,
        'password': password,
        'remember_me': 1,
        'ref': '',
    }).encode('utf-8')
    headers = {
        'User-Agent': data['ua'] or 'Mozilla/5.0',
        'Cookie': cookies.cookie_header(data['cookies']),
        'Content-Type': 'application/x-www-form-urlencoded',
        'Accept': ACCEPT_HTML,
        'Accept-Language': ACCEPT_LANG,
        'Referer': BASE + '/login/',
    }
    req = urllib.request.Request(BASE + '/login/', data=payload, headers=headers)
    try:
        resp = _opener().open(req, timeout=DEFAULT_TIMEOUT)
        body = resp.read()
        hdrs = {k.lower(): v for k, v in resp.headers.items()}
    except urllib.error.HTTPError as e:
        body = e.read()
        hdrs = {k.lower(): v for k, v in (e.headers or {}).items()}
    if hdrs.get('content-encoding') == 'gzip' and body[:2] == b'\x1f\x8b':
        try:
            body = gzip.decompress(body)
        except Exception:
            pass
    text = body.decode('utf-8', 'replace')

    # 登录成功：页面不再是登录表单且出现 Sign Out
    if 'Sign Out' in text or 'signout' in text.lower():
        set_cookies = hdrs.get('set-cookie', '')
        pairs = {}
        for m in re.finditer(r'(ips4_[A-Za-z_]+)=([^;,\s]+)', set_cookies):
            pairs[m.group(1)] = m.group(2)
        if pairs:
            cookies.set_login(pairs)
        return status()

    err = parse.parse_login_error(text)
    raise FetchError(err or '登录失败：账号或密码错误', status=401)


def logout():
    cookies.clear_login()
    return status()
