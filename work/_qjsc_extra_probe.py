# -*- coding: utf-8 -*-
"""验证：不 import global 的模块，额外加 -M global 是否仍能编译。"""
import os
import re
import subprocess
import tempfile

QJSC = r'E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe'
SRC = "import bridge from 'bridge';\nconsole.log(typeof bridge.Shell);\n"

d = tempfile.mkdtemp(prefix='qjsc_extra_')
with open(os.path.join(d, 't.js'), 'w', encoding='utf-8', newline='\n') as f:
    f.write(SRC)

for extra, tag in ([['-M', 'bridge'], 'bridgeonly'],
                   [['-M', 'bridge', '-M', 'global'], 'bridge+global']):
    r = subprocess.run([QJSC, '-m'] + extra + ['-N', 'tst', '-o', 't.js.c', '-c', 't.js'],
                       cwd=d, capture_output=True)
    c = os.path.join(d, 't.js.c')
    n = 0
    if os.path.exists(c):
        txt = open(c, encoding='latin-1').read()
        m = re.search(r'const uint8_t\s+\w+\[\d+\]\s*=\s*\{(.*?)\};', txt, re.S)
        if m:
            n = len(re.findall(r'0x[0-9a-fA-F]{2}', m.group(1)))
    print(tag, 'rc=', r.returncode, 'bytes=', n,
          'err=', r.stderr.decode('utf-8', 'replace').strip()[:200])
