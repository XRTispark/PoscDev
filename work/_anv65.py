# -*- coding: utf-8 -*-
import json,io,re
d=json.load(io.open(r'work\_rp2156_atoms_v2.json',encoding='utf-8')); A=d['app.js.bin']
print("total",len(A))
def f(pat,lim=14):
    r=[x for x in A if re.search(pat,x)]
    print("\n### %s -> %d"%(pat,len(r)))
    for x in r[:lim]: print("   ",x[:160].replace("\n","\\n"))
for p in [r'^file://',r'base64',r'^data:',r'^https?://',r'app\.js',r'penguard|require|jsapi\.',
          r'savePath',r'translate\(|scale\(',r'^/userdisk',r'overhead|OVERHEAD']:
    f(p)
