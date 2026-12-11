import re
p = r'E:\A CODING\LoliCVi\.analysis\8001687764241362.0_5_63\index.js.bin'
b = open(p,'rb').read()
# utf16le runs: printable ascii or CJK (as utf-16le pairs). collect any 2-byte-aligned run of "char + \x00" (ascii) OR arbitrary utf16
# Simpler: find all sequences of UTF-16LE chars where the high byte is 0 or in CJK low range
runs = []
i = 0
n = len(b)
cur = []
while i + 1 < n:
    lo = b[i]; hi = b[i+1]
    code = lo | (hi << 8)
    # printable: ascii 0x20-0x7e with hi==0, or CJK 0x4e00-0x9fff
    ok = (hi == 0 and 0x20 <= lo <= 0x7e) or (0x4e <= hi <= 0x9f)
    if ok:
        cur.append(code); i += 2
    else:
        if len(cur) >= 3:
            runs.append(''.join(chr(c) for c in cur))
        cur = []; i += 2
if len(cur) >= 3: runs.append(''.join(chr(c) for c in cur))
keys = ['Pictures','Screenshots','file://','userdisk','相册','图库','图片','.jpg','.png','.jpeg','Favorite','loli','gallery','/tmp','mkdir','cp ','rm ','ls ','downloadFile','savePath','base64','asset://','http']
for idx,t in enumerate(runs):
    if any(k.lower() in t.lower() for k in keys):
        print('%4d | %s' % (idx, t[:180]))
