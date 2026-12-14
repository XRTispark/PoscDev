# -*- coding: utf-8 -*-
import io,json
d=json.load(io.open(r'work\harmony_8001793430496591\atoms_v2.json',encoding='utf-8'))
s=json.load(io.open(r'work\harmony_8001793430496591\strings_scan.json',encoding='utf-8'))
print("atoms",len(d),"strings",len(s))
keys=['pixiv.yuki','icatw','alcy','xjh','paugram','loliapi','wsrv','loli']
for k in keys:
    hits=[x for x in d if isinstance(x,str) and k in x]
    print(k, len(hits), hits[:3])
