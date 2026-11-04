# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from translators import translate_file

for p in [r'examples\primes.py', r'examples\factorial.cpp', r'examples\sum.java']:
    js, errs, warns = translate_file(p)
    print('=== %s ===' % p)
    if errs:
        for e in errs:
            print('  ERR:', e)
    else:
        print(js)
    print()