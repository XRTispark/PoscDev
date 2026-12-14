# -*- coding: utf-8 -*-
"""检查 randompic 页面里 $npage / globalModule / bridge 的使用点。"""
import re

P = r'E:\A CODING\LoliCVi\projects\randompic\pages\index\index.js'
s = open(P, encoding='utf-8').read()

print('$npage      count =', s.count('$npage'))
print('globalModule count =', s.count('globalModule'))
print('bridge       count =', s.count('bridge'))

for m in re.finditer(r'.{70}\$npage.{120}', s, re.S):
    print('---')
    print(m.group(0))
