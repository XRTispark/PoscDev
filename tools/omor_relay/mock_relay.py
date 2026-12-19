# -*- coding: utf-8 -*-
"""omorashi relay mock: serves the JSON API + /f/ media endpoints for VM testing."""
import argparse
import base64
import io
import json
import os
import re
import sys
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image, ImageDraw

LOG = '/tmp/mock_relay.log'


def make_png(color, label):
    im = Image.new('RGB', (600, 400), color)
    d = ImageDraw.Draw(im)
    d.rectangle([20, 20, 580, 380], outline='white', width=6)
    d.text((40, 40), label, fill='white')
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=85)
    return buf.getvalue()


IMG1 = make_png((30, 80, 160), 'MOCK IMAGE 1')
IMG2 = make_png((160, 60, 40), 'MOCK IMAGE 2')
VID = open('/tmp/demo.mp4','rb').read() if os.path.exists('/tmp/demo.mp4') else (b'\x00\x00\x00\x18ftypmp42' + (b'MOCKVIDEO' * 4096))


def log(msg):
    with open(LOG, 'a') as f:
        f.write('%s %s\n' % (time.strftime('%H:%M:%S'), msg))


def unhex(seg):
    raw = bytes.fromhex(seg)
    return raw.decode('utf-8')


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, fmt, *a):
        sys.stderr.write('[mock] ' + (fmt % a) + '\n')

    def _send(self, status, body, ctype='application/json', extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode('utf-8')
            ctype = 'application/json; charset=utf-8'
        self.send_response(status)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        if extra:
            for k, v in extra.items():
                self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _json(self, obj):
        self._send(200, obj)

    def do_POST(self):
        ln = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(ln)
        try:
            body = json.loads(raw.decode('utf-8') or '{}')
        except Exception:
            body = {}
        log('POST %s body=%s' % (self.path, body))
        u = urllib.parse.urlsplit(self.path)
        if u.path == '/api/login':
            if body.get('auth') and body.get('password'):
                H.logged_in = True
                H.user = body['auth']
                self._json({'ok': True, 'loggedIn': True, 'user': H.user})
            else:
                self._json({'ok': True, 'loggedIn': False, 'error': 'bad_credentials'})
            return
        if u.path == '/api/logout':
            H.logged_in = False
            self._json({'ok': True, 'loggedIn': False, 'user': ''})
            return
        self._json({'ok': False, 'error': 'not_found'})

    def do_GET(self):
        u = urllib.parse.urlsplit(self.path)
        q = urllib.parse.parse_qs(u.query)
        path = u.path
        log('GET %s' % self.path)

        if path == '/api/login':
            auth = (q.get('auth') or [''])[0]
            pwd = (q.get('password') or [''])[0]
            if auth and pwd:
                H.logged_in = True
                H.user = auth
                self._json({'ok': True, 'loggedIn': True, 'user': auth})
            else:
                self._json({'ok': False, 'error': 'login_failed',
                            'message': '缺少账号或密码', 'detail': '缺少账号或密码'})
            return

        if path == '/api/logout':
            H.logged_in = False
            H.user = ''
            self._json({'ok': True, 'loggedIn': False, 'user': ''})
            return

        if path == '/api/health':
            self._json({'ok': True, 'cfOk': True, 'loggedIn': H.logged_in,
                        'user': H.user, 'version': 'mock-1.0'})
            return

        if path == '/api/forums':
            self._json({'ok': True, 'sections': [
                {'title': 'Omorashi', 'forums': [
                    {'id': 15, 'title': 'Omorashi General', 'desc': '讨论与分享',
                     'posts': 1234, 'lastPostBy': 'alice', 'href': '/forum/15-omorashi-general/'},
                    {'id': 16, 'title': 'Second Board', 'desc': '第二个测试板块',
                     'posts': 45, 'lastPostBy': 'bob', 'href': '/forum/16-second-board/'},
                ]},
                {'title': 'Off Topic', 'forums': [
                    {'id': 20, 'title': 'Hangout', 'desc': '闲聊',
                     'posts': 9, 'lastPostBy': 'carol', 'href': '/forum/20-hangout/'},
                ]},
            ]})
            return

        if path == '/api/forum':
            fid = int(q.get('id', ['15'])[0] or 15)
            page = int(q.get('page', ['1'])[0] or 1)
            self._json({
                'ok': True, 'forumId': fid,
                'title': 'Omorashi General' if fid == 15 else 'Board %d' % fid,
                'page': page, 'pages': 2,
                'topics': [
                    {'id': 129411, 'title': '测试话题一：图片与视频', 'author': 'alice',
                     'replies': 5, 'views': 120, 'pinned': True, 'locked': False,
                     'timeText': '1 小时前', 'href': '/topic/129411-test/'},
                    {'id': 129412, 'title': '测试话题二：分页 ' + str(page), 'author': 'bob',
                     'replies': 0, 'views': 7, 'pinned': False, 'locked': True,
                     'timeText': '昨天', 'href': '/topic/129412-test2/'},
                ],
            })
            return

        if path == '/api/topic':
            tid = int(q.get('id', ['129411'])[0] or 129411)
            page = int(q.get('page', ['1'])[0] or 1)
            img_url = 'https://www.omorashi.org/uploads/monthly_2024_01/mock1.jpg'
            self._json({
                'ok': True, 'title': '测试话题一：图片与视频', 'topicId': tid,
                'page': page, 'pages': 1,
                'posts': [
                    {'id': 1, 'author': 'alice', 'group': 'Members', 'timeText': '1 小时前',
                     'quoted': '被引用的内容', 'body': '这是第一段正文。\n\n这是第二段正文，用于测试多段。',
                     'images': [
                         {'thumb': img_url, 'full': img_url},
                         {'thumb': 'https://www.omorashi.org/uploads/monthly_2024_01/mock2.jpg',
                          'full': 'https://www.omorashi.org/uploads/monthly_2024_01/mock2.jpg'},
                     ],
                     'videos': [
                         {'name': 'demo.mp4', 'src': 'https://www.omorashi.org/uploads/monthly_2024_01/demo.mp4',
                          'attach': None, 'sizeText': '40 KB'},
                     ]},
                    {'id': 2, 'author': 'bob', 'group': 'Guests', 'timeText': '2 小时前',
                     'quoted': '', 'body': '第二楼回复。', 'images': [], 'videos': []},
                ],
            })
            return

        if path == '/api/search':
            if not q.get('type'):
                self._json({'ok': False, 'error': 'bad_request', 'message': 'type required'})
                return
            kw = q.get('q', [''])[0]
            self._json({
                'ok': True, 'count': 1, 'page': 1, 'pages': 1,
                'results': [
                    {'topicId': 129411, 'title': '测试话题一：' + kw, 'author': 'alice',
                     'forum': 'Omorashi General', 'time': '1 小时前',
                     'href': '/topic/129411-test/'},
                ],
            })
            return

        if path == '/api/img':
            target = q.get('u', [''])[0]
            data = IMG2 if 'mock2' in target else IMG1
            log('  /api/img target=%s len=%d' % (target, len(data)))
            self._send(200, data, 'image/jpeg')
            return

        if path == '/api/media':
            target = q.get('u', [''])[0]
            log('  /api/media target=%s' % target)
            self._send(200, VID, 'video/mp4')
            return

        if path.startswith('/f/'):
            parts = path.split('/')
            # /f/img/<hex>, /f/media/<hex>, /f/attach/<id>/<hex>/<name>
            if len(parts) >= 4 and parts[2] == 'img':
                target = unhex(parts[3])
                data = IMG2 if 'mock2' in target else IMG1
                log('  /f/img target=%s len=%d' % (target, len(data)))
                self._send(200, data, 'image/jpeg')
                return
            if len(parts) >= 4 and parts[2] == 'media':
                target = unhex(parts[3])
                log('  /f/media target=%s' % target)
                rng = self.headers.get('Range')
                if rng and rng.startswith('bytes='):
                    m = re.match(r'bytes=(\d*)-(\d*)', rng)
                    a = int(m.group(1) or 0)
                    b = int(m.group(2) or (len(VID) - 1))
                    b = min(b, len(VID) - 1)
                    chunk = VID[a:b + 1]
                    self._send(206, chunk, 'video/mp4', {
                        'Content-Range': 'bytes %d-%d/%d' % (a, b, len(VID)),
                        'Accept-Ranges': 'bytes',
                    })
                else:
                    self._send(200, VID, 'video/mp4', {'Accept-Ranges': 'bytes'})
                return
            if len(parts) >= 6 and parts[2] == 'attach':
                if not H.logged_in:
                    self._json({'ok': False, 'error': 'login_required'})
                    return
                log('  /f/attach id=%s name=%s' % (parts[3], parts[5]))
                self._send(200, VID, 'video/mp4')
                return

        self._json({'ok': False, 'error': 'not_found', 'message': path})


H.logged_in = False
H.user = ''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=3080)
    ap.add_argument('--host', default='0.0.0.0')
    a = ap.parse_args()
    open(LOG, 'w').close()
    srv = ThreadingHTTPServer((a.host, a.port), H)
    sys.stderr.write('[mock] listening on %s:%d\n' % (a.host, a.port))
    srv.serve_forever()


if __name__ == '__main__':
    main()
