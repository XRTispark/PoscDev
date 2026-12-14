# -*- coding: utf-8 -*-
import io
p=r'docs\接力开发交接文档.md'
L=io.open(p,encoding='utf-8').read().split('\n')
for a,b in [(116,135),(976,1012)]:
    print("===== %d-%d ====="%(a,b))
    for i in range(a-1,min(b,len(L))):
        print(i+1, L[i])
    print()
