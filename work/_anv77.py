# -*- coding: utf-8 -*-
import zipfile,re,io
raw=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr').read('app.js.bin')
# proper utf16 CJK: find runs where high byte in 4e-9f and low byte plausible
runs=[]
i=0; n=len(raw)
while i < n-1:
    if 0x4e <= raw[i+1] <= 0x9f:
        j=i; buf=[]
        while j < n-1 and (0x20 <= raw[j] <= 0x7e and raw[j+1]==0x00 or 0x4e <= raw[j+1] <= 0x9f):
            buf.append(raw[j:j+2]); j+=2
        if len(buf)>=2:
            t=b''.join(buf).decode('utf-16-le','replace')
            if re.search(r'[\u4e00-\u9fff]',t): runs.append((i,t))
        i=j
    else: i+=1
uniq=[]
for o,t in runs:
    if t not in uniq: uniq.append(t)
print("utf16 cjk uniq",len(uniq))
io.open(r'work\_rp2156_cjk.txt','w',encoding='utf-8',newline='\n').write("\n".join(uniq))
for s in uniq[:120]: print("  ",s[:100])
