import json, urllib.request, urllib.error, uuid, time

BASE = 'https://www.123pan.cn'
KEY = 'DjgcVv-Mre9d'
UID = '1814725468'
FILEID = 48008453
SIZE = 2684354560
ETAG = '0141520eb47256eeb9b1cf00ddbbac4a'
REFERER = 'https://1814725468.share.123pan.cn/123pan/' + KEY

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')

def req(method, path, body=None, extra=None):
    url = BASE + path
    h = {
        'User-Agent': UA,
        'Accept': 'application/json, text/plain, */*',
        'Content-Type': 'application/json;charset=UTF-8',
        'Referer': REFERER,
        'Origin': 'https://www.123pan.cn',
        'platform': 'web',
        'App-Version': '3.2.0',
        'LoginUuid': str(uuid.uuid4()).replace('-', ''),
    }
    if extra: h.update(extra)
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, resp.read().decode('utf-8', 'replace')[:700]
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8', 'replace')[:700]
    except Exception as e:
        return 'ERR', str(e)[:300]

print('=== bytes-charge ===')
print(req('GET', '/api/share/bytes-charge?shareKey=' + KEY))
print('=== visitor/info ===')
print(req('GET', '/api/share/visitor/info'))
print('=== statistics ===')
print(req('POST', '/api/share/statistics', {'ShareKey': KEY, 'behavior': 1, 'superAdmin': None}))
print('=== download/info with full headers ===')
body = {'ShareKey': KEY, 'FileID': FILEID, 'S3keyFlag': UID + '-0',
        'Size': SIZE, 'Etag': ETAG, 'OrderId': None}
print(req('POST', '/api/v2/share/download/info', body))
print('=== download/info with LoginUuid + Authorization empty ===')
print(req('POST', '/api/v2/share/download/info', body,
         {'Authorization': ''}))
print('=== a/api variant ===')
print(req('POST', '/a/api/v2/share/download/info', body))
print('=== batch_download_share_info ===')
print(req('POST', '/api/v2/file/batch_download_share_info',
         {'ShareKey': KEY, 'fileIdList': [{'FileId': FILEID}]}))
