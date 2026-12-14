# -*- coding: utf-8 -*-
"""导出 v1.7.9 正确的 771 个 atom，替换旧的 449 条导出。"""
import io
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
        out.append((d[pos:pos+need].decode('utf-16-le' if w else 'latin-1'),w))
        pos+=need
    return cnt,out,pos
d=io.open(r'work\device_randomimage2\app.js.bin','rb').read()
cnt,items,end=parse(d)
lines=["# 随机图 v1.7.9 app.js.bin atom 表（正确解析，%d 项）"%cnt,
       "# 源: work/device_randomimage2/app.js.bin  37924 B  表尾 0x%x"%end,
       "# 格式: 标准 LEB128 count；每项 v: wide=v&1, n=v>>1",
       "# 生成: 2026-12-12  替代旧的文件（旧文件只有 449 条，是 b>>1 bug 的产物）",""]
for i,(t,w) in enumerate(items):
    lines.append("%4d  %s  %s" % (i, "W" if w else "N", t))
io.open(r'work\atoms_rp179_v2.txt','w',encoding='utf-8',newline='\n').write("\n".join(lines))
print("count",cnt,"end",hex(end),"bytes beyond table",len(d)-end)
print("last 6:",[t for t,_ in items[-6:]])
