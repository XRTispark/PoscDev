# -*- coding: utf-8 -*-
import io
p=r'docs\reports\pstore_1.1.40_analysis.html'
L=io.open(p,encoding='utf-8').read().split("\n")
for i in (376,458,1111,1131,1154):
    print("=== line",i+1,"===")
    print(L[i])
    print()
