# -*- coding: utf-8 -*-
"""看 editingKey 的所有使用点，确认旧实现有没有提交回调。"""
import re

P = r'E:\A CODING\LoliCVi\projects\randompic\pages\index\index.js'
s = open(P, encoding='utf-8').read().splitlines()
for i, l in enumerate(s, start=1):
    if 'editingKey' in l or 'lastSavePath' in l:
        print(i, l)
