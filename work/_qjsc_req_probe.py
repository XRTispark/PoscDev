import os, re, subprocess, tempfile, hashlib

QJSC = r'E:\A CODING\LoliCVi\projects\randompic\qjsc20200705.exe'

SRC = (
    "var m = null;\n"
    "try { m = require('global'); } catch (e) { m = null; }\n"
    "console.log('m=' + (m ? 'yes' : 'no'));\n"
)


def run(extra, tag):
    d = tempfile.mkdtemp(prefix='qjsc_req_' + tag + '_')
    with open(os.path.join(d, 't.js'), 'w', encoding='utf-8', newline='\n') as f:
        f.write(SRC)
    r = subprocess.run([QJSC, '-m'] + extra + ['-N', 'tst', '-o', 't.js.c', '-c', 't.js'],
                       cwd=d, capture_output=True)
    data = b''
    c = os.path.join(d, 't.js.c')
    if os.path.exists(c):
        txt = open(c, encoding='latin-1').read()
        m = re.search(r'const uint8_t\s+\w+\[\d+\]\s*=\s*\{(.*?)\};', txt, re.S)
        if m:
            data = bytes(int(x, 16) for x in re.findall(r'0x([0-9a-fA-F]{2})', m.group(1)))
    print('%-10s rc=%d bytes=%d md5=%s' % (tag, r.returncode, len(data),
                                          hashlib.md5(data).hexdigest()[:10] if data else '-'))
    err = r.stderr.decode('utf-8', 'replace').strip()
    if err:
        print('   stderr:', err[:200])
    if data:
        i = data.find(b'global')
        print('   "global" atom at', i)
    return data


run([], 'plain')
run(['-M', 'global'], 'Mglobal')
