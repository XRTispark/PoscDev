# -*- coding: utf-8 -*-
"""看 qjsc 同时 -M bridge -M global 生成的 C 里是否两个模块都被初始化。"""
import os
import re
import subprocess
import tempfile

QJSC = r'E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe'

SRC = (
    "import bridge from 'bridge';\n"
    "import globalModule from 'global';\n"
    "console.log(typeof bridge, typeof globalModule);\n"
)

d = tempfile.mkdtemp(prefix='qjsc_multi2_')
src = os.path.join(d, 't.js')
with open(src, 'w', encoding='utf-8', newline='\n') as f:
    f.write(SRC)

r = subprocess.run([QJSC, '-m', '-M', 'bridge', '-M', 'global',
                    '-N', 'tst', '-o', 't.js.c', '-c', 't.js'],
                   cwd=d, capture_output=True)
print('rc =', r.returncode)
c = os.path.join(d, 't.js.c')
txt = open(c, encoding='latin-1').read()
print('--- full C ---')
print(txt)
print('--- init calls ---')
for m in re.finditer(r'js_init_module\w*', txt):
    print(' ', m.group(0))
print('extern lines:', [l for l in txt.splitlines() if 'extern' in l])
