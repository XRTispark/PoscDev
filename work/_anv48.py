# -*- coding: utf-8 -*-
import zipfile,json,io,re
zo=zipfile.ZipFile(r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr')
lines=io.open(r'work\atoms_rp2156.txt',encoding='utf-8').read().splitlines()
A=[l.split('|',1)[1] if '|' in l else '' for l in lines]
out=[]
def ctx(idx,label,n=4):
    out.append("--- %s (atom %d) ---"%(label,idx))
    for i in range(max(0,idx-n),min(len(A),idx+n+1)):
        out.append("  %4d %s"%(i,A[i].replace("\n","\\n")))
for idx,lab in [(324,'64hex'),(330,'appid-1off'),(327,'update dir'),(328,'sslip'),(329,'ip:8443'),
                (144,'pixiv yuki'),(925,'save root'),(306,'inbox'),(293,'Pictures'),
                (1725,'cfg_search'),(1672,'updates url')]:
    ctx(idx,lab)
out.append("")
out.append("=== stats ===")
out.append("zip entries: %d ; libs: %d ; atoms: %d ; app.js.bin: %d B"%(len(zo.namelist()),len([n for n in zo.namelist() if n.startswith('libs/')]),len(A),len(zo.read('app.js.bin'))))
zh=sum(1 for a in A if re.search(r'[\u4e00-\u9fff]',a))
out.append("atoms with CJK: %d (%.1f%%)"%(zh,100.0*zh/len(A)))
urls=sorted({a for a in A if a.startswith('http')})
out.append("url atoms: %d"%len(urls))
for u in urls: out.append("  "+u)
io.open(r'work\_rp2156_ctx.txt','w',encoding='utf-8',newline='\n').write("\n".join(out))
print("ok")
