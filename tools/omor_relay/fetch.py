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
import http.cookiejar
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


class LoginFailed(FetchError):
    error = 'login_failed'
    message = '登录失败（账号或密码错误）'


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

    if status == 200 and not binary and _looks_like_challenge(body, hdrs):
        if allow_retry:
            cookies.ensure(force=True)
            return raw(url, binary=binary, byte_range=byte_range, referer=referer,
                       timeout=timeout, allow_retry=False, extra_headers=extra_headers)
        raise ChallengeError()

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
    """板块页。按 slug -> /forum/<id>/ -> /forum/<id>-x/ 依次试，解析为空换下一个。"""
    page = max(1, int(page or 1))
    candidates = []
    if slug:
        candidates.append('%s/forum/%d-%s/' % (BASE, forum_id, slug))
    candidates.append('%s/forum/%d/' % (BASE, forum_id))
    candidates.append('%s/forum/%d-x/' % (BASE, forum_id))
    last_err = None
    for base in candidates:
        url = base + ('page/%d/' % page if page > 1 else '')
        try:
            html = get_html(url, referer=BASE + '/forums/')[2]
            res = parse.parse_forum(html, forum_id, page)
            valid = bool(res.get('topics')) or 'data-role="tableRows"' in html \
                or 'cForumTopicTable' in html or 'No topics' in html \
                or 'There are no topics' in html
            if valid:
                return res
            last_err = FetchError('板块页 %s 解析为空' % url)
        except FetchError as e:
            last_err = e
            if e.error in ('cf_expired', 'timeout', 'login_required') or getattr(e, 'status', 0) >= 500:
                raise
            continue
    raise last_err or FetchError('板块页打开失败')


def get_topic(topic_id, slug='', page=1):
    """帖子页。slug 缺失时用 /topic/<id>-x/；404 或解析为空时换下一个。"""
    page = max(1, int(page or 1))
    candidates = []
    if slug:
        candidates.append('%s/topic/%d-%s/' % (BASE, topic_id, slug))
    candidates.append('%s/topic/%d-x/' % (BASE, topic_id))
    if slug:
        candidates.append('%s/topic/%d-x/' % (BASE, topic_id))
    last_err = None
    for base in candidates:
        url = base + ('page/%d/' % page if page > 1 else '')
        try:
            html = get_html(url, referer=BASE + '/forums/')[2]
            res = parse.parse_topic(html, topic_id, page)
            if res.get('posts') or 'data-role="commentFeed"' in html or 'cPost' in html:
                return res
            last_err = FetchError('帖子页 %s 解析为空' % url)
        except FetchError as e:
            last_err = e
            if e.error in ('cf_expired', 'timeout', 'login_required') or getattr(e, 'status', 0) >= 500:
                raise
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


def _seed_jar(cookie_dict):
    """把缓存里的 cookie 装进 CookieJar，好让登录重定向全程带上并收下 Set-Cookie。"""
    jar = http.cookiejar.CookieJar()
    for k, v in (cookie_dict or {}).items():
        if not v:
            continue
        jar.set_cookie(http.cookiejar.Cookie(
            0, k, v, None, False, ALLOW_HOST, True, False, '/', True,
            True, None, False, None, None, {}))
    return jar


def login(auth, password, allow_retry=True):
    """表单登录。成功后把会话 cookie 写进缓存。返回 status()。

    IPS 4 登录必须带 `_processLogin=usernamepassword` 和登录页里的 `ref`，
    且登录 cookie 是在 302 响应里下发的——所以要带 CookieJar 跟完整跳转。
    """
    html = get_html(BASE + '/login/')[2]
    csrf = parse.parse_csrf(html)
    if not csrf:
        raise FetchError('登录页没有 csrfKey（可能被 CF 挑战或站点改版）')
    m = re.search(r'name=["\']ref["\'][^>]*value=["\']([^"\']*)["\']', html)
    ref = m.group(1) if m else ''

    data = cookies.load()
    payload = urllib.parse.urlencode({
        'csrfKey': csrf,
        'ref': ref,
        'auth': auth,
        'password': password,
        '_processLogin': 'usernamepassword',
        'remember_me': '1',
    }).encode('utf-8')

    # 不要带旧的登录 cookie，否则「输错密码」时也会被误判成已登录
    seed = {k: v for k, v in (data['cookies'] or {}).items()
            if k not in cookies.LOGIN_COOKIES}
    jar = _seed_jar(seed)
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))
    headers = {
        'User-Agent': data['ua'] or 'Mozilla/5.0',
        'Accept': ACCEPT_HTML,
        'Accept-Language': ACCEPT_LANG,
        'Accept-Encoding': 'gzip',
        'Content-Type': 'application/x-www-form-urlencoded',
        'Referer': BASE + '/login/',
        'Origin': BASE,
    }
    req = urllib.request.Request(BASE + '/login/', data=payload, headers=headers)
    status_code = 0
    resp_headers = {}
    body = b''
    try:
        with opener.open(req, timeout=DEFAULT_TIMEOUT) as resp:
            status_code = resp.getcode()
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            body = resp.read()
    except urllib.error.HTTPError as e:
        status_code = e.code
        resp_headers = {k.lower(): v for k, v in (e.headers or {}).items()}
        try:
            body = e.read()
        except Exception:
            body = b''
    except socket.timeout:
        raise FetchTimeout('登录请求超时')
    except urllib.error.URLError as e:
        if isinstance(getattr(e, 'reason', None), socket.timeout):
            raise FetchTimeout('登录请求超时')
        raise FetchError('登录网络错误: %s' % getattr(e, 'reason', e))

    if resp_headers.get('content-encoding') == 'gzip' and body[:2] == b'\x1f\x8b':
        try:
            body = gzip.decompress(body)
        except Exception:
            pass
    text = body.decode('utf-8', 'replace')

    if status_code == 403 and _looks_like_challenge(body, resp_headers):
        if allow_retry:
            cookies.ensure(force=True)
            return login(auth, password, allow_retry=False)
        raise ChallengeError()

    pairs = {}
    for c in jar:
        if c.name and c.value:
            pairs[c.name] = c.value
    # 兜底：有些实现 CookieJar 收不到 302 的 Set-Cookie
    for hdr in (resp_headers.get('set-cookie') or '').split('\n'):
        for mm in re.finditer(r'(ips4_[A-Za-z_]+)=([^;,\s]+)', hdr):
            pairs.setdefault(mm.group(1), mm.group(2))

    if pairs.get('ips4_member_id'):
        cookies.set_login(pairs)
        st = status()
        if st.get('loggedIn'):
            return st

    if 'Sign Out' in text:
        if pairs:
            cookies.set_login(pairs)
        st = status()
        if st.get('loggedIn'):
            return st
        raise LoginFailed('登录已提交，但站点未保持登录态（cookie 可能被拒）')

    err = parse.parse_login_error(text)
    if err:
        raise LoginFailed(err)
    if pairs.get('ips4_member_id'):
        cookies.set_login(pairs)
        st = status()
        if st.get('loggedIn'):
            return st
        raise LoginFailed('登录已提交，但站点未保持登录态（cookie 可能被拒）')
    raise LoginFailed('站点未返回登录 cookie：账号或密码可能不对（也可试试邮箱登录）')


def logout():
    cookies.clear_login()
    return status()
