import re
b = open(r'E:\A CODING\LoliCVi\work\_rp2156_x\app.js.bin', 'rb').read()

def dump(a, z, minlen=2, label=''):
    print('=== %s [%d..%d] ===' % (label, a, z))
    for m in re.finditer(rb'[\x20-\x7e]{%d,}' % minlen, b[a:z]):
        print('  @%-7d %s' % (a + m.start(), m.group().decode('ascii', 'replace')))

# The IME cluster: 10265 startTextEdit, 10302/10356 textEditFinished
dump(10230, 10620, 2, 'IME cluster')

print()
dump(48300, 48600, 3, 'around 48410 textEditFinished')

print()
for key in [b'apolloTextEditClosed', b'textEditClosed', b'editConfirmed', b'confirm', b'cancel', b'value']:
    idxs = []
    i = b.find(key)
    while i >= 0:
        idxs.append(i)
        i = b.find(key, i + 1)
    print(key.decode(), idxs[:12], 'count=', len(idxs))
