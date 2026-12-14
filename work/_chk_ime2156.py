import io, re, sys
p = r'E:\A CODING\LoliCVi\work\_rp2156_x\app.js.bin'
b = open(p, 'rb').read()
print('size', len(b))

def ctx(key, span=260):
    k = key.encode()
    out = []
    i = b.find(k)
    while i >= 0:
        seg = b[max(0, i - span):i + span]
        out.append(i)
        i = b.find(k, i + 1)
    return out

for key in ['startTextEdit', 'textEditFinished', 'closeTextEdit', 'global']:
    print('---', key, ctx(key))
