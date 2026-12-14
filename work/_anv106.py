# -*- coding: utf-8 -*-
import re
p='tools/analyze/qjs_atoms_v2.py'
s=open(p,encoding='utf-8').read()
print(len(s))
print('has b>>1 count bug:', 'v |= (b >> 1) << s' in s)
