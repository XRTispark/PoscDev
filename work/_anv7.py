# -*- coding: utf-8 -*-
import io
p=r'docs\reports\pstore_1.1.40_analysis.html'
s=io.open(p,encoding='utf-8').read()
for k in ['9056','9,056','16,215','memo 回溯','无显式标志','48/48 全解']:
    print(k, s.count(k))
print('---')
for line in s.split('\n'):
    if '16,215' in line or '已废弃' in line:
        print(line[:260])
        print()
