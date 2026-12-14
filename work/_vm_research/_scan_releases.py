import json
p = r'E:\A CODING\LoliCVi\work\_vm_research\downloads__releases.json'
d = json.load(open(p, encoding='utf-8'))
rels = d if isinstance(d, list) else d.get('data', d.get('releases', []))
print('total releases:', len(rels))
for r in rels:
    name = r.get('name') or r.get('tag_name') or ''
    low = name.lower()
    if 'x7' in low or 'rk3562' in low or 'orange' in low or 'y02' in low:
        print()
        print('RELEASE:', name, '| tag:', r.get('tag_name'), '| assets:', len(r.get('assets', [])))
        for a in r.get('assets', []):
            print('   ', a.get('name'), a.get('size'), a.get('browser_download_url'))
        body = (r.get('body') or '')
        for line in body.splitlines():
            if ('MD5' in line or 'md5' in line or '网盘' in line or 'pan' in line.lower() or '.img' in line or 'model' in line.lower() or 'RK3562' in line or 'X7' in line):
                print('   BODY:', line.strip()[:200])
