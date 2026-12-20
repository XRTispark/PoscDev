# -*- coding: utf-8 -*-
"""cf_clearance / IPS 会话 cookie 的获取与刷新（Windows + Edge CDP）。

为什么需要这个模块：
  omorashi.org 整站在 Cloudflare managed challenge 之后。实测纯 HTTP 库
  （urllib / curl / curl_cffi 各种指纹）与 `--headless` 浏览器全部 403；
  只有 **有头** Edge + 独立 user-data-dir 能通过挑战，产出 cf_clearance，
  之后同一 UA 的普通 HTTP 请求才 200。

所以流程是两段式：
  1) 起一个独立 profile 的 Edge，用 CDP 打开站点，等挑战自己过去；
  2) 从 CDP 里把所有 cookie + UA 抠出来，落盘给 fetch.py 用。

cf_clearance 绑 IP + UA + 浏览器指纹，且会过期；因此 fetch 一旦 403，
调用 ensure(force=True) 重走一次第 1 步。

依赖：标准库 + websocket-client（本项目环境已装 1.9.2）。
"""
import json
import os
import subprocess
import time
import urllib.parse
import urllib.request

try:
    import websocket  # type: ignore
except ImportError:
    raise SystemExit('缺少依赖 websocket-client，请先执行：\n'
                     '  py -3 -m pip install websocket-client')

BASE = 'https://www.omorashi.org'
CACHE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '.cache')
COOKIE_FILE = os.path.join(CACHE_DIR, 'cookies.json')

EDGE = r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
EDGE_FALLBACK = r'C:\Program Files\Microsoft\Edge\Application\msedge.exe'
PROFILE_DIR = os.path.join(CACHE_DIR, 'edge_profile')
CDP_PORT = 9334

# 这些是 CF 挑战派生的，刷新时整体替换
CF_COOKIES = ('cf_clearance', '__cf_bm', 'cf_chl_1', 'cf_chl_prog', 'cf_chl_2')
# 这些是登录态，刷新 clearance 时必须保留
LOGIN_COOKIES = ('ips4_member_id', 'ips4_login_key', 'ips4_pass_hash',
                 'ips4_IPSSessionFront', 'ips4_IPSSessionAdmin', 'ips4_ipsTimezone',
                 'ips4_guestTermsDismissed', 'ips4_hasJS', 'ips4_noCache')


class CookieError(RuntimeError):
    pass


def _now():
    return time.strftime('%Y-%m-%dT%H:%M:%S')


def load():
    """读缓存；不存在返回空结构。"""
    try:
        with open(COOKIE_FILE, encoding='utf-8') as f:
            data = json.load(f)
    except (IOError, OSError, ValueError):
        return {'cookies': {}, 'ua': '', 'fetched_at': ''}
    data.setdefault('cookies', {})
    data.setdefault('ua', '')
    data.setdefault('fetched_at', '')
    return data


def save(cookies, ua):
    if not os.path.isdir(CACHE_DIR):
        os.makedirs(CACHE_DIR)
    data = {'cookies': cookies, 'ua': ua, 'fetched_at': _now()}
    tmp = COOKIE_FILE + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tmp, COOKIE_FILE)
    return data


def has_clearance():
    c = load()['cookies']
    return bool(c.get('cf_clearance')) and bool(load()['ua'])


def cookie_header(cookies=None):
    if cookies is None:
        cookies = load()['cookies']
    return '; '.join('%s=%s' % (k, v) for k, v in cookies.items() if v)


# ------------------------------------------------------------------ CDP

def _edge_path():
    for p in (EDGE, EDGE_FALLBACK):
        if os.path.isfile(p):
            return p
    raise CookieError('找不到 msedge.exe，请确认 Edge 安装路径')


def _http_json(path, method='GET', timeout=10):
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (CDP_PORT, path), method=method)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def _cdp_alive():
    try:
        _http_json('/json/version', timeout=3)
        return True
    except Exception:
        return False


def _launch_edge():
    if _cdp_alive():
        return
    if not os.path.isdir(PROFILE_DIR):
        os.makedirs(PROFILE_DIR)
    args = ['--remote-debugging-port=%d' % CDP_PORT,
            '--user-data-dir=%s' % PROFILE_DIR,
            '--no-first-run', '--no-default-browser-check',
            '--window-size=1100,850', '--window-position=100,80',
            'about:blank']
    try:
        subprocess.Popen([_edge_path()] + args, close_fds=True)
    except OSError as e:
        raise CookieError('启动 Edge 失败: %s' % e)
    for _ in range(40):
        time.sleep(0.5)
        if _cdp_alive():
            return
    raise CookieError('Edge 起了但 CDP 端口 %d 没响应' % CDP_PORT)


class _Cdp(object):
    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=90)
        self.seq = 0

    def call(self, method, params=None, timeout=60):
        self.seq += 1
        self.ws.send(json.dumps({'id': self.seq, 'method': method, 'params': params or {}}))
        end = time.time() + timeout
        while time.time() < end:
            msg = json.loads(self.ws.recv())
            if msg.get('id') == self.seq:
                if 'error' in msg:
                    raise CookieError('CDP %s 失败: %s' % (method, msg['error']))
                return msg.get('result', {})
        raise CookieError('CDP %s 超时' % method)

    def eval(self, expr):
        r = self.call('Runtime.evaluate', {'expression': expr, 'returnByValue': True})
        return r.get('result', {}).get('value')

    def close(self):
        try:
            self.ws.close()
        except Exception:
            pass


def _wait_passed(cdp, expect_marker='cForumGrid', timeout=100):
    """轮询直到挑战页被真实页面取代。"""
    start = time.time()
    last = ''
    while time.time() - start < timeout:
        time.sleep(2)
        try:
            info = cdp.eval(
                "document.title+'|'+(document.body?document.body.innerText.slice(0,40):'')"
                "+'|'+(document.documentElement.innerHTML.indexOf(%r)>=0)" % expect_marker)
        except Exception as e:
            last = 'eval error: %s' % e
            continue
        if not info:
            continue
        title, _, flag = info.rsplit('|', 2)
        last = info[:120]
        if flag.strip() == 'true':
            return True
        if title.strip() in ('Forums - Omorashi', ) or title.strip().endswith('- Omorashi'):
            # 页面已是真实站点（首页可能没有 cForumGrid 之外的标记）
            return True
    raise CookieError('Cloudflare 挑战未在 %ds 内通过（最后状态: %s）' % (timeout, last or 'unknown'))


def refresh(timeout=100):
    """走一遍有头 Edge + CDP，取回 cf_clearance 与 UA。返回 {cookies, ua}。"""
    _launch_edge()
    tab = _http_json('/json/new?%s' % urllib.parse.quote(BASE, safe=''), method='PUT')
    cdp = _Cdp(tab['webSocketDebuggerUrl'])
    try:
        cdp.call('Page.enable')
        cdp.call('Network.enable')
        try:
            _wait_passed(cdp, timeout=timeout)
        except CookieError:
            # 挑战可能还没加载完就判定失败；再给一轮
            time.sleep(5)
            _wait_passed(cdp, timeout=timeout)
        ua = cdp.eval('navigator.userAgent') or ''
        raw = cdp.call('Network.getAllCookies', timeout=30).get('cookies', [])
    finally:
        cdp.close()

    fresh = {}
    for c in raw:
        try:
            if not c.get('domain', '').endswith('omorashi.org'):
                continue
        except AttributeError:
            continue
        fresh[c['name']] = c['value']

    if 'cf_clearance' not in fresh:
        raise CookieError('通过挑战但没拿到 cf_clearance')

    old = load()['cookies']
    merged = dict(old)
    for k, v in fresh.items():
        merged[k] = v
    data = save(merged, ua)
    return data


def ensure(force=False):
    """保证有可用的 clearance；必要时重刷。返回 {cookies, ua}。"""
    data = load()
    if force or not data['cookies'].get('cf_clearance'):
        return refresh()
    return data


def set_login(cookie_pairs):
    """登录成功后把登录 cookie 合进缓存（不动 CF 项）。"""
    data = load()
    c = dict(data['cookies'])
    c.update(cookie_pairs)
    return save(c, data['ua'] or '')


def clear_login():
    data = load()
    c = dict(data['cookies'])
    for k in LOGIN_COOKIES:
        if k in c and (k != 'ips4_IPSSessionFront'):
            c.pop(k, None)
    return save(c, data['ua'] or '')


if __name__ == '__main__':
    import sys
    try:
        d = refresh() if '--force' in sys.argv else ensure()
        print('cookies: %s' % ', '.join(sorted(d['cookies'])))
        print('ua: %s' % d['ua'])
        print('len(clearance): %d' % len(d['cookies'].get('cf_clearance', '')))
    except CookieError as e:
        print('ERROR: %s' % e)
        sys.exit(1)
