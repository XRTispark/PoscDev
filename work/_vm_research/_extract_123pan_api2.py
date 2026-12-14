import re
p = r'E:\A CODING\LoliCVi\work\_vm_research\123pan_index.js'
s = open(p, encoding='utf-8', errors='replace').read()

def ctx(needle, before=220, after=260, limit=40):
    print(f'===== {needle!r} =====')
    for m in list(re.finditer(re.escape(needle), s))[:limit]:
        print(repr(s[max(0,m.start()-before):m.end()+after]))
        print('---')

ctx('/share/visitor/info')
ctx('/share/statistics')
ctx('/share/landing')
ctx('/share/bytes-charge')
ctx('/v2/file/batch_download_share_info')
ctx('/restful/goapi/v1/reacquire/content/payment')
ctx('visitorId')
ctx('ShareKey:', 160, 200)
