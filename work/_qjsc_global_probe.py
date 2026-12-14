# -*- coding: utf-8 -*-
"""1) 不声明 -M global 时 compile 是否报错；2) 声明 -M global 后字节码是否不同。"""
import os
import re
import subprocess
import tempfile
import hashlib

QJSC = r'E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe'
SRC = (
    "import globalModule from 'global';\n"
    "var g = new globalModule.Global();\n"
    "console.log(typeof g.startTextEdit);\n"
)


def run(extra, tag):
    d = tempfile.mkdtemp(prefix='qjsc_' + tag + '_')
    with open(os.path.join(d, 't.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(SRC)
    r = subprocess.run([QJSC, '-m'] + extra + ['-N', 'tst', '-o', 't.js.c', '-c', 't.js'],
                       cwd=d, capture_output=True)
    c = os.path.join(d, 't.js.c')
    data = b''
    if os.path.exists(c):
        txt = open(c, encoding='latin-1').read()
        m = re.search(r'const uint8_t\s+\w+\[\d+\]\s*=\s*\{(.*?)\};', txt, re.S)
        if m:
            vals = [int(x, 16) for x in re.findall(r'0x([0-9a-fA-F]{2})', m.group(1))]
            data = bytes(vals)
    print(tag, 'rc=', r.returncode, 'bytes=', len(data),
          'md5=', hashlib.md5(data).hexdigest()[:12] if data else '-')
    err = r.stderr.decode('utf-8', 'replace').strip()
    if err:
        print('  stderr:', err[:400])
    return data


a = run([], 'noM')
b = run(['-M', 'global'], 'withM')
print('identical bytes:', a == b)
