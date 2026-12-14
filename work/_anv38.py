# -*- coding: utf-8 -*-
import json,io
m=json.load(io.open(r'pstoredownload\manifest.json',encoding='utf-8'))
print(type(m), list(m.keys())[:12] if isinstance(m,dict) else len(m))
# find our appid
def walk(o,path=""):
    if isinstance(o,dict):
        for k,v in o.items(): walk(v,path+"/"+str(k))
    elif isinstance(o,list):
        for i,v in enumerate(o): walk(v,path+"[%d]"%i)
    else:
        pass
s=json.dumps(m,ensure_ascii=False)
i=s.find('8001793430496591')
print("found at",i)
print(s[max(0,i-900):i+900])
