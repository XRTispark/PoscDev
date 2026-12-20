# -*- coding: utf-8 -*-
"""omorashi.org 中转服务（PC 侧，Python3 标准库）。

为什么要中转：站点在 Cloudflare managed challenge 之后，词典笔的 QuickJS
跑不了挑战脚本。本机（PC）用有头 Edge 过挑战拿到 cf_clearance，再由这里
统一抓取、解析成干净 JSON / 媒体流，设备只连局域网里的这个服务。

用法：
    python relay.py                 # 0.0.0.0:3080
    python relay.py --port 3081
    python relay.py --refresh       # 只刷新 cookie 后退出

端点（全部 JSON，除媒体）：
    GET  /api/health
    GET  /api/forums
    GET  /api/forum?id=&slug=&page=
    GET  /api/topic?id=&slug=&page=
    GET  /api/search?q=&type=&page=
    POST /api/login   {auth,password}
    POST /api/logout
    GET  /api/img?u=
    GET  /api/media?u=          (支持 Range)
    GET  /api/attach?id=&key=&name=
    GET  /api/page?u=
    GET  /f/img/<hex>               (无 query 版，给设备 downloadFile 用)
    GET  /f/media/<hex>             (无 query 版，支持 Range)
    GET  /f/attach/<id>/<hexkey>/<name>
"""
import argparse
import json
import os
import socket
import sys
import threading
import traceback
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import cookies  # noqa: E402
    import fetch as F  # noqa: E402
    import parse  # noqa: E402
except ModuleNotFoundError as _e:
    _name = getattr(_e, 'name', '') or str(_e)
    if _name == 'websocket':
        raise SystemExit('缺少依赖 websocket-client，请先执行：\n'
                         '  py -3 -m pip install websocket-client')
    raise SystemExit('缺少同目录模块 %s。relay.py 不能单独运行，必须和 '
                     'cookies.py / fetch.py / parse.py 放在同一个文件夹里：\n'
                     '  cd tools\\omor_relay\n'
                     '  py -3 relay.py --port 3080\n'
                     '（Windows 可直接运行 start_relay.cmd）' % _name)

VERSION = '1.0.0'
DEFAULT_PORT = 3080

# 媒体 Content-Type 兜底（站点有时不给正确类型）
EXT_CT = {
    '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
    '.gif': 'image/gif', '.webp': 'image/webp', '.bmp': 'image/bmp',
    '.mp4': 'video/mp4', '.m4v': 'video/mp4', '.webm': 'video/webm',
    '.mov': 'video/quicktime', '.mp3': 'audio/mpeg', '.m4a': 'audio/mp4',
    '.zip': 'application/zip',
}


def ext_of(url):
    path = urllib.parse.urlsplit(url).path
    base = os.path.basename(path)
    if '.' in base:
        return '.' + base.rsplit('.', 1)[1].lower()
    return ''


def unhex(seg, limit=8192):
    """路径式端点用：把 hex 还原成 URL 字符串。

    设备端 downloadFile 会丢掉 URL 的 query（实测，见 docs/笔上DSH-miniapp分析.md），
    所以给设备的下载地址必须把参数编进路径。hex 比 base64url 好实现（纯 ES5）。
    """
    seg = seg or ''
    if not seg:
        return ''
    if len(seg) > limit or len(seg) % 2:
        raise F.FetchError('bad hex length', status=400)
    try:
        raw = bytes.fromhex(seg)
    except ValueError:
        raise F.FetchError('bad hex', status=400)
    try:
        return raw.decode('utf-8')
    except UnicodeDecodeError:
        raise F.FetchError('bad hex utf-8', status=400)


class Handler(BaseHTTPRequestHandler):
    server_version = 'omorRelay/' + VERSION
    protocol_version = 'HTTP/1.1'

    # -------------------------------------------------------------- 底层
    def log_message(self, fmt, *args):
        sys.stderr.write('[%s] %s\n' % (self.log_date_time_string(), fmt % args))

    def _cors(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')

    def _json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self._cors()
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _fail(self, err, status=200):
        """错误一律 HTTP 200 + ok:false，设备侧只需判 ok。"""
        msg = getattr(err, 'message', '') or str(err)
        self._json({'ok': False, 'error': getattr(err, 'error', 'error'),
                    'message': msg, 'detail': msg}, status)

    def _bytes(self, status, headers, body, *, ctype=None, download_name=None,
               cache='public, max-age=86400'):
        self.send_response(status)
        self.send_header('Content-Type', ctype or headers.get('content-type') or 'application/octet-stream')
        self.send_header('Content-Length', str(len(body)))
        rng = headers.get('content-range')
        if rng:
            self.send_header('Content-Range', rng)
        self.send_header('Accept-Ranges', headers.get('accept-ranges') or 'bytes')
        self.send_header('Cache-Control', cache)
        if download_name:
            quoted = urllib.parse.quote(download_name.encode('utf-8'))
            self.send_header('Content-Disposition',
                             "attachment; filename*=UTF-8''%s" % quoted)
        self._cors()
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    # -------------------------------------------------------------- 路由
    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.send_header('Content-Length', '0')
        self.end_headers()

    def do_GET(self):
        try:
            self._route_get()
        except F.FetchError as e:
            self._fail(e)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            self._fail(F.FetchError('内部错误: %s' % e))

    def do_POST(self):
        try:
            self._route_post()
        except F.FetchError as e:
            self._fail(e)
        except Exception as e:  # noqa: BLE001
            traceback.print_exc()
            self._fail(F.FetchError('内部错误: %s' % e))

    def _q(self):
        return urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query,
                                     keep_blank_values=True)

    def _one(self, q, key, default=''):
        return (q.get(key) or [default])[0]

    def _int(self, q, key, default=1):
        try:
            return int(self._one(q, key, str(default)) or default)
        except ValueError:
            return default

    def _route_get(self):
        parts = urllib.parse.urlsplit(self.path)
        path = parts.path.rstrip('/') or '/'
        q = self._q()

        if path in ('/', '/api/health'):
            st = F.status()
            return self._json({'ok': True, 'cfOk': st['cfOk'], 'loggedIn': st['loggedIn'],
                               'user': st['user'], 'version': VERSION,
                               'detail': st['detail']})

        if path == '/api/forums':
            return self._json(dict(F.get_forums(), ok=True))

        if path == '/api/forum':
            fid = self._int(q, 'id', 0)
            if not fid:
                raise F.FetchError('缺少 id', status=400)
            return self._json(dict(F.get_forum(fid, self._one(q, 'slug'),
                                               self._int(q, 'page', 1)), ok=True))

        if path == '/api/topic':
            tid = self._int(q, 'id', 0)
            if not tid:
                raise F.FetchError('缺少 id', status=400)
            return self._json(dict(F.get_topic(tid, self._one(q, 'slug'),
                                               self._int(q, 'page', 1)), ok=True))

        if path == '/api/search':
            term = self._one(q, 'q').strip()
            if not term:
                raise F.FetchError('缺少 q', status=400)
            kind = self._one(q, 'type', 'forums_topic')
            return self._json(dict(F.get_search(term, kind, self._int(q, 'page', 1)),
                                   ok=True))

        # 设备端 $falcon.jsapi.http.request 的 POST 实测发不出 body（Content-Length: 0），
        # 所以登录/登出同时支持 GET query，客户端统一走 GET。
        if path == '/api/login':
            auth = self._one(q, 'auth').strip()
            pwd = self._one(q, 'password')
            if not auth or not pwd:
                raise F.FetchError('缺少账号或密码', status=400)
            st = F.login(auth, pwd)
            if not st.get('loggedIn'):
                raise F.LoginFailed('登录已提交但会话未保持登录态，请检查账号/密码')
            return self._json({'ok': True, 'loggedIn': st['loggedIn'],
                               'user': st['user'], 'cfOk': st['cfOk']})

        if path == '/api/logout':
            st = F.logout()
            return self._json({'ok': True, 'loggedIn': st['loggedIn'], 'user': ''})

        if path == '/api/img':
            u = F.check_url(self._one(q, 'u'))
            st, hdrs, body = F.get_bytes(u, referer='https://www.omorashi.org/')
            return self._bytes(st, hdrs, body, ctype=EXT_CT.get(ext_of(u)))

        if path == '/api/media':
            u = F.check_url(self._one(q, 'u'))
            rng = self.headers.get('Range')
            st, hdrs, body = F.get_bytes(u, byte_range=rng,
                                         referer='https://www.omorashi.org/',
                                         timeout=120)
            return self._bytes(st, hdrs, body, ctype=EXT_CT.get(ext_of(u)),
                               cache='public, max-age=3600')

        if path == '/api/attach':
            aid = self._one(q, 'id')
            key = self._one(q, 'key')
            if not aid:
                raise F.FetchError('缺少 id', status=400)
            name = self._one(q, 'name') or ('attachment-%s' % aid)
            u = ('https://www.omorashi.org/applications/core/interface/file/attachment.php'
                 '?id=%s&key=%s' % (urllib.parse.quote(aid), urllib.parse.quote(key)))
            st, hdrs, body = F.get_bytes(u, referer='https://www.omorashi.org/',
                                         timeout=120)
            return self._bytes(st, hdrs, body,
                               ctype=EXT_CT.get(ext_of(name)) or hdrs.get('content-type'),
                               download_name=name)

        if path == '/api/page':
            u = F.check_url(self._one(q, 'u'))
            html = F.get_html(u)[2]
            body = html.encode('utf-8')
            return self._bytes(200, {'content-type': 'text/html; charset=utf-8'}, body,
                               cache='no-store')

        # ---- 无 query 的路径式端点（给设备 downloadFile 用，见 unhex 注释）----
        if path.startswith('/f/'):
            segs = [urllib.parse.unquote(s) for s in path.split('/') if s]
            # ['f', kind, ...]
            if len(segs) >= 3 and segs[1] == 'img':
                u = F.check_url(unhex(segs[2]))
                st, hdrs, body = F.get_bytes(u, referer='https://www.omorashi.org/')
                return self._bytes(st, hdrs, body, ctype=EXT_CT.get(ext_of(u)))

            if len(segs) >= 3 and segs[1] == 'media':
                u = F.check_url(unhex(segs[2]))
                rng = self.headers.get('Range')
                st, hdrs, body = F.get_bytes(u, byte_range=rng,
                                             referer='https://www.omorashi.org/',
                                             timeout=120)
                return self._bytes(st, hdrs, body, ctype=EXT_CT.get(ext_of(u)),
                                   cache='public, max-age=3600')

            if len(segs) >= 4 and segs[1] == 'attach':
                aid = segs[2]
                key = unhex(segs[3])
                if not aid:
                    raise F.FetchError('缺少 id', status=400)
                name = segs[4] if len(segs) >= 5 else ('attachment-%s' % aid)
                u = ('https://www.omorashi.org/applications/core/interface/file/attachment.php'
                     '?id=%s&key=%s' % (urllib.parse.quote(aid), urllib.parse.quote(key)))
                st, hdrs, body = F.get_bytes(u, referer='https://www.omorashi.org/',
                                             timeout=120)
                return self._bytes(st, hdrs, body,
                                   ctype=EXT_CT.get(ext_of(name)) or hdrs.get('content-type'),
                                   download_name=name)

            raise F.FetchError('未知端点: %s' % path, status=404)

        raise F.FetchError('未知端点: %s' % path, status=404)

    def _route_post(self):
        path = urllib.parse.urlsplit(self.path).path.rstrip('/')
        length = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(length) if length else b''
        try:
            payload = json.loads(raw.decode('utf-8')) if raw else {}
        except ValueError:
            payload = {}
        if not isinstance(payload, dict):
            payload = {}

        if path == '/api/login':
            auth = str(payload.get('auth') or '').strip()
            pwd = str(payload.get('password') or '')
            if not auth or not pwd:
                raise F.FetchError('缺少账号或密码', status=400)
            st = F.login(auth, pwd)
            if not st.get('loggedIn'):
                raise F.LoginFailed('登录已提交但会话未保持登录态，请检查账号/密码')
            return self._json({'ok': True, 'loggedIn': st['loggedIn'],
                               'user': st['user'], 'cfOk': st['cfOk']})

        if path == '/api/logout':
            st = F.logout()
            return self._json({'ok': True, 'loggedIn': st['loggedIn'], 'user': ''})

        if path == '/api/refresh':
            cookies.refresh()
            st = F.status()
            return self._json({'ok': True, 'cfOk': st['cfOk'],
                               'loggedIn': st['loggedIn'], 'user': st['user']})

        raise F.FetchError('未知端点: %s' % path, status=404)


def lan_ips():
    ips = []
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            s.connect(('8.8.8.8', 80))
            ips.append(s.getsockname()[0])
        finally:
            s.close()
    except Exception:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ip = info[4][0]
            if ip not in ips and not ip.startswith('127.'):
                ips.append(ip)
    except Exception:
        pass
    return ips


def main(argv=None):
    ap = argparse.ArgumentParser(description='omorashi.org relay')
    ap.add_argument('--port', type=int, default=DEFAULT_PORT)
    ap.add_argument('--host', default='0.0.0.0')
    ap.add_argument('--refresh', action='store_true', help='只刷新 cookie 后退出')
    ap.add_argument('--no-preflight', action='store_true', help='启动时不检查 CF')
    args = ap.parse_args(argv)

    if args.refresh:
        try:
            d = cookies.refresh()
            print('cookie 已刷新（%d 项，clearance %d 字符）'
                  % (len(d['cookies']), len(d['cookies'].get('cf_clearance', ''))))
            return 0
        except cookies.CookieError as e:
            print('刷新失败: %s' % e)
            return 1

    if not args.no_preflight:
        try:
            data = cookies.ensure()
            print('cookie: %d 项（%s）' % (len(data['cookies']), data['fetched_at']))
        except cookies.CookieError as e:
            print('警告: 取 cookie 失败（%s），服务仍启动，首个请求会再试' % e)

    httpd = ThreadingHTTPServer((args.host, args.port), Handler)
    httpd.daemon_threads = True
    print('omor relay %s 监听 http://%s:%d' % (VERSION, args.host, args.port))
    for ip in lan_ips():
        print('  设备可用地址: http://%s:%d' % (ip, args.port))
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print('\n停止')
    finally:
        httpd.server_close()
    return 0


if __name__ == '__main__':
    sys.exit(main())
