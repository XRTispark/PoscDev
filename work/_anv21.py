# -*- coding: utf-8 -*-
import zipfile,json,hashlib,io
p=r'pstoredownload\8001793430496591_随机图片-和谐_2.15.6.amr'
z=zipfile.ZipFile(p)
m=json.loads(z.read('manifest.json').decode('utf-8'))

def leb(d,i):
    v=0;s=0
    while True:
        b=d[i];i+=1; v|=(b&0x7f)<<s
        if not (b&0x80): return v,i
        s+=7

d=z.read('app.js.bin')
ver=d[0]
cnt,pos=leb(d,1)
print("version_byte=%d atom_count=%d" % (ver,cnt))
atoms=[]
for _ in range(cnt):
    v,pos=leb(d,pos)
    w,n=v&1,v>>1
    need=n*2 if w else n
    atoms.append(d[pos:pos+need].decode('utf-16-le' if w else 'latin-1'))
    pos+=need
print("table_end=0x%x  body_bytes=%d" % (pos,len(d)-pos))
print("trailing_hex=%s" % d[pos:pos+8].hex())

out=io.open(r'work\atoms_rp2156.txt','w',encoding='utf-8',newline='\n')
for i,t in enumerate(atoms):
    out.write("%4d|%s\n"%(i,t.replace("\n","\\n")))
out.close()
print("dumped work/atoms_rp2156.txt")

# cert verify
bad=0; okc=0
for name,rec in m['cert'].items():
    try: data=z.read(name)
    except KeyError:
        print("MISSING IN ZIP:",name); bad+=1; continue
    if rec['size']!=len(data) or rec['md5']!=hashlib.md5(data).hexdigest():
        print("BAD:",name,rec['size'],len(data)); bad+=1
    else: okc+=1
print("cert ok=%d bad=%d total=%d" % (okc,bad,len(m['cert'])))
print("zip entries=%d" % len(z.infolist()))
