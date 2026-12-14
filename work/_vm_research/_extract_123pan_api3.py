import re
p = r'E:\A CODING\LoliCVi\work\_vm_research\123pan_index.js'
s = open(p, encoding='utf-8', errors='replace').read()

def ctx(needle, before=300, after=400, limit=12):
    print(f'===== {needle!r} =====')
    for m in list(re.finditer(re.escape(needle), s))[:limit]:
        print(repr(s[max(0,m.start()-before):m.end()+after]))
        print('---')

ctx('5112')
ctx('5113')
ctx('App-Version')
ctx('Platform')
ctx('Content-Type')
ctx('Authorization')
ctx('AppVersion')
ctx('"app-version"')
ctx('loginDownloadList')
ctx('getShareBytesCharge')
ctx('bytes-charge')
