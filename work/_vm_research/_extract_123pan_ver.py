import re
p = r'E:\A CODING\LoliCVi\work\_vm_research\123pan_index.js'
s = open(p, encoding='utf-8', errors='replace').read()

# find module defining .p = version, look for p:"x.y.z" and A.p usages
print('=== version-like strings ===')
for m in list(re.finditer(r'\bp\s*[:=]\s*["\'](\d+\.\d+\.\d+[^"\']*)["\']', s))[:30]:
    print(m.group(0), 'at', m.start())
print()
print('=== contexts containing App-Version near a number ===')
for m in list(re.finditer(r'App-Version', s))[:6]:
    print(repr(s[max(0,m.start()-300):m.end()+120]))
    print('---')
print()
print('=== dykey ===')
for m in list(re.finditer(r'dykey', s))[:10]:
    print(repr(s[max(0,m.start()-200):m.end()+200]))
    print('---')
