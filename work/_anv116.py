# -*- coding: utf-8 -*-
import io,re
p='docs/随机图片2.15.6逆向分析.md'
s=io.open(p,encoding='utf-8').read()
# check for remaining suspicious numbers
for pat in ['4~5 倍','~100 KB','~1.35 MB','62 个方法','990–1023','14869']:
    print(pat, s.count(pat))
print('len',len(s),'lines',s.count('\n')+1)
