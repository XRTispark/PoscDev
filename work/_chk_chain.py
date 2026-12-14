import re
p = r"work\loli_ref\libjsapi_bridge.so"
b = open(p,"rb").read()
def chain(off, n=40):
    out=[]
    pos=off
    for _ in range(n):
        end=b.find(b"\x00",pos)
        if end<0: break
        s=b[pos:end]
        if not s: break
        try: s=s.decode()
        except: break
        out.append(s)
        pos=end+1
    return out
for name in [b"Fetch\x00", b"Audio\x00", b"RimeIme\x00", b"Dbase\x00"]:
    i=0
    while True:
        j=b.find(name,i)
        if j<0: break
        print("==",name, j, chain(j))
        i=j+1
