# -*- coding: utf-8 -*-
import zipfile,io
def leb(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1; v|=(b&0x7f)<<s
        if not (b&0x80): return v,i
        s+=7
def parse(d):
    cnt,pos=leb(d,1); out=[]
    for _ in range(cnt):
        v,pos=leb(d,pos); w,n=v&1,v>>1
        need=n*2 if w else n
        out.append(d[pos:pos+need].decode('utf-16-le' if w else 'latin-1'))
        pos+=need
    return cnt,out,pos
p=r'C:\Users\34784\Downloads\8001793430496591__随机图片-和谐.amr'
z=zipfile.ZipFile(p); d=z.read('app.js.bin')
cnt,items,end=parse(d)
print("atoms",cnt,"end",hex(end))
print("first 12",items[:12])
# compare with clean
c=io.open(r'work\pkg_144_clean\app.js.bin','rb').read()
c2,it2,e2=parse(c)
diff=[(i,a,b) for i,(a,b) in enumerate(zip(items,it2)) if a!=b]
print("clean atoms",c2,"end",hex(e2))
print("diff count",len(diff))
for x in diff[:10]: print(x)
print("byte diffs:",[i for i in range(min(len(d),len(c))) if d[i]!=c[i]][:10])
