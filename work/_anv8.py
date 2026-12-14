# -*- coding: utf-8 -*-
import io
p=r'docs\reports\pstore_1.1.40_analysis.html'
s=io.open(p,encoding='utf-8').read()
for i,line in enumerate(s.split('\n'),1):
    if '9,056' in line:
        idx=[j for j in range(len(line)) if line.startswith('9,056',j)]
        for j in idx:
            print(i, '...'+line[max(0,j-60):j+40].replace('\n',''))
