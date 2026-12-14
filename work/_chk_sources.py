import io, re
p = r'E:\A CODING\LoliCVi\projects\randompic\pages\index\index.js'
s = io.open(p, encoding='utf-8').read()
i = s.find('var SOURCES')
seg = s[i:i+5000]
ids = re.findall(r"id:\s*'([a-zA-Z]+)'", seg)
print('source ids:', ids)
print('dead occurrences in segment:', seg.count('dead'))
print('tabs count:', seg.count('label:'))
for m in re.finditer(r"id:\s*'([a-zA-Z]+)'", seg):
    print(' ', m.group(1), 'at', i + m.start(), 'dead_near:', 'dead' in seg[m.start():m.start()+700])
