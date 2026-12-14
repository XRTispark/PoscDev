# -*- coding: utf-8 -*-
"""探针：qjsc 是否支持同时 -M bridge -M global 两个外部模块。"""
import os
import subprocess
import tempfile

QJSC = r'E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe'

SRC = (
    "import bridge from 'bridge';\n"
    "import globalModule from 'global';\n"
    "console.log(typeof bridge, typeof globalModule);\n"
)

d = tempfile.mkdtemp(prefix='qjsc_multi_')
src = os.path.join(d, 't.js')
with open(src, 'w', encoding='utf-8', newline='\n') as f:
    f.write(SRC)

r = subprocess.run([QJSC, '-m', '-M', 'bridge', '-M', 'global',
                    '-N', 'tst', '-o', 't.js.c', '-c', 't.js'],
                   cwd=d, capture_output=True)
print('rc =', r.returncode)
print('stdout:', r.stdout.decode('utf-8', 'replace')[:600])
print('stderr:', r.stderr.decode('utf-8', 'replace')[:600])
c = os.path.join(d, 't.js.c')
print('c exists =', os.path.exists(c))
if os.path.exists(c):
    txt = open(c, encoding='latin-1').read()
    print('c size =', len(txt))
    # 看使用了哪些 external module 符号
    import re
    for m in re.finditer(r'js_init_module\w*|extern\s+\w+\s+\w+;', txt):
        print('  ', m.group(0))
