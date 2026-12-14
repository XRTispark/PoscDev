# -*- coding: utf-8 -*-
import zipfile,re,io,struct
p=r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr'
z=zipfile.ZipFile(p)
d=z.read('libs/libjsapi_penguard.so')
# --- dynsym via section headers
def u32(o): return struct.unpack_from('<I',d,o)[0]
e_shoff=u32(0x20); e_shentsize=struct.unpack_from('<H',d,0x2e)[0]; e_shnum=struct.unpack_from('<H',d,0x30)[0]; e_shstrndx=struct.unpack_from('<H',d,0x32)[0]
secs=[]
for i in range(e_shnum):
    o=e_shoff+i*e_shentsize
    name,typ,flags,addr,off,size,link,info,align,entsize=struct.unpack_from('<IIIIIIIIII',d,o)
    secs.append(dict(name=name,typ=typ,off=off,size=size,link=link,entsize=entsize))
shstr=secs[e_shstrndx]
def secname(n):
    e=d.index(b'\0',shstr['off']+n); return d[shstr['off']+n:e].decode()
byname={secname(s['name']):s for s in secs}
dyn=byname.get('.dynsym'); dstr=byname.get('.dynstr')
print("dynsym entsize",dyn['entsize'],"size",dyn['size'])
n=dyn['size']//dyn['entsize']
names=[]
for i in range(n):
    o=dyn['off']+i*dyn['entsize']
    st_name=u32(o); st_value=u32(o+4); st_size=u32(o+8); st_info=d[o+12]; st_other=d[o+13]; st_shndx=struct.unpack_from('<H',d,o+14)[0]
    if st_name:
        e=d.index(b'\0',dstr['off']+st_name)
        nm=d[dstr['off']+st_name:e].decode()
        names.append((nm,st_value,st_size,st_info&0xf,st_shndx))
for nm,v,sz,t,sh in names:
    print("%-42s value=%08x size=%-6d type=%d shndx=%d"%(nm,v,sz,t,sh))
