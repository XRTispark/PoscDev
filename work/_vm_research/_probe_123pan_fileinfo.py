import json, urllib.request, urllib.parse, urllib.error

UA = ('Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
KEY = 'DjgcVv-Mre9d'
REFERER = 'https://1814725468.share.123pan.cn/123pan/' + KEY

def get(url, extra=None):
    h = {'User-Agent': UA, 'Accept': 'application/json, text/plain, */*',
         'Referer': REFERER, 'platform': 'web', 'App-Version': '3.2.0'}
    if extra: h.update(extra)
    r = urllib.request.Request(url, headers=h)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.read().decode('utf-8', 'replace')
    except urllib.error.HTTPError as e:
        return 'HTTP%d %s' % (e.code, e.read().decode('utf-8','replace')[:400])
    except Exception as e:
        return 'ERR ' + str(e)[:300]

def listing(parent):
    q = urllib.parse.urlencode({
        'limit': 100, 'next': 0, 'orderBy': 'file_name',
        'orderDirection': 'asc', 'shareKey': KEY,
        'ParentFileId': parent, 'Page': 1,
    })
    return get('https://www.123pan.cn/a/api/share/get?' + q)

for parent in (0, 48107131, 47978234, 48008375):
    print('===== ParentFileId', parent, '=====')
    txt = listing(parent)
    try:
        d = json.loads(txt)
        for it in d['data']['InfoList']:
            print(json.dumps(it, ensure_ascii=False))
    except Exception:
        print(txt[:800])
    print()
