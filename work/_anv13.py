# -*- coding: utf-8 -*-
import io,json
d=json.load(io.open(r'work\harmony_8001793430496591\atoms_v2.json',encoding='utf-8'))
print(type(d), (list(d)[:5] if isinstance(d,dict) else len(d)))
