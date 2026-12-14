import re
b = open(r'E:\A CODING\LoliCVi\work\_rp2156_x\app.js.bin', 'rb').read()

def dump(a, z, label, minlen=1):
    print('=== %s [%d..%d] ===' % (label, a, z))
    for m in re.finditer(rb'[\x20-\x7e]{%d,}' % minlen, b[a:z]):
        print('  @%-7d %r' % (a + m.start(), m.group().decode('ascii', 'replace')))

dump(10250, 10430, 'IME atoms')
print()
dump(15880, 16140, 'startTextEdit option atoms')
print()
dump(48390, 48480, 'event regex atoms')
print()
dump(48350, 48520, 'event regex wider')
