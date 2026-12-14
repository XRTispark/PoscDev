import re
p = r'E:\A CODING\LoliCVi\work\_vm_research\123pan_index.js'
s = open(p, encoding='utf-8', errors='replace').read()

# all quoted strings that look like api paths
paths = sorted(set(re.findall(r'["\'](/[A-Za-z0-9_\-./]{4,120})["\']', s)))
keys = ('share','download','visitor','no-sign','token','traffic','appeal','order','sign','s3','file','get','info')
print('=== API-ish paths ===')
for x in paths:
    low = x.lower()
    if any(k in low for k in keys) and 'node_modules' not in low:
        print(x)

print()
print('=== contexts around no-sign ===')
for m in re.finditer(r'no-sign', s):
    print(repr(s[max(0,m.start()-160):m.end()+220]))
    print('---')

print()
print('=== contexts around visitor ===')
for m in list(re.finditer(r'visitor', s))[:20]:
    print(repr(s[max(0,m.start()-140):m.end()+180]))
    print('---')
