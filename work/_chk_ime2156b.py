import re
b = open(r'E:\A CODING\LoliCVi\work\_rp2156_x\app.js.bin', 'rb').read()

def strings_in(a, z, minlen=2):
    seg = b[a:z]
    return re.findall(rb'[\x20-\x7e]{%d,}' % minlen, seg)

print('=== region 9700..10600 ===')
for s in strings_in(9700, 10600):
    print(' ', s.decode('ascii', 'replace'))

print()
print('=== region 15900..16300 ===')
for s in strings_in(15900, 16300):
    print(' ', s.decode('ascii', 'replace'))
