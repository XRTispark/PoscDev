# -*- coding: utf-8 -*-
"""看 randompic 页面里怎么用 bridge（方法名清单），以及 app.js 里是否有全局暴露。"""
import re

P = r'E:\A CODING\LoliCVi\projects\randompic\pages\index\index.js'
s = open(P, encoding='utf-8').read()
print('--- bridge 用法 ---')
for m in re.finditer(r'bridge\.\w+', s):
    print(' ', m.group(0))

A = r'E:\A CODING\LoliCVi\projects\randompic\app.js'
a = open(A, encoding='utf-8').read()
print('\n--- app.js 行数', len(a.splitlines()), '---')
print('globalModule in app.js:', a.count('globalModule'))
for m in re.finditer(r'import .* from .*;', a):
    print(' ', m.group(0))
