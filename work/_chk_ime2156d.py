import re
b = open(r'E:\A CODING\LoliCVi\work\_rp2156_x\app.js.bin', 'rb').read()

cands = ['editConfirmed', 'confirmed', 'isConfirm', 'isConfirmed', 'text', 'value', 'content',
         'result', 'data', 'code', 'status', 'ok', 'success', 'uuid', 'id', 'type',
         'requestIMAppShow', 'textEditFinished', 'apolloTextEditClosed',
         'startTextEdit', 'closeTextEdit', 'finishTextEdit', 'stopTextEdit',
         'editConfirmed', 'cancelTextEdit', 'ime', 'IME', 'input']
for c in cands:
    k = c.encode()
    n = b.count(k)
    print('%-22s %d' % (c, n))
