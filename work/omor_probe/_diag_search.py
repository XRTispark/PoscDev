# -*- coding: utf-8 -*-
import io, re, sys
sys.stdout.reconfigure(encoding='utf-8')
h = io.open(r'E:\A CODING\LoliCVi\work\omor_probe\srch1.html', encoding='utf-8').read()
m = re.search(r'Page\s+(\d+)\s+of\s+(\d+)', h)
print('PageOf', m.groups() if m else None)
print('maxA', re.findall(r"max=['\"](\d+)['\"][^>]{0,120}name=['\"]page['\"]", h)[:3])
print('maxB', re.findall(r"name=['\"]page['\"][^>]{0,120}max=['\"](\d+)['\"]", h)[:3])
print('lastrel', re.findall(r"rel=['\"]last['\"][^>]*href=['\"][^'\"]*?/page/(\d+)/", h)[:3])
print('counts', re.findall(r'([\d,]+)\s+results?', h)[:5])
i = h.find('ipsPagination')
print(h[i:i+400].replace('\n', ' ') if i > 0 else 'no ipsPagination')
print('streamitems', len(re.findall(r'ipsStreamItem', h)))
