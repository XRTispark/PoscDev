# -*- coding: utf-8 -*-
import io,re
A=[l.split('|',1)[1] if '|' in l else '' for l in io.open(r'work\atoms_rp2156.txt',encoding='utf-8').read().splitlines()]
def find(pat,limit=12):
    r=[(i,a) for i,a in enumerate(A) if re.search(pat,a)]
    print("[%s] %d hits"%(pat,len(r)))
    for i,a in r[:limit]: print("   %4d %s"%(i,a[:150]))
find(r'penguard')
find(r'copyFile|md5Hex|freeSpace|srvAlive|readAt|runUserScript|makeDirs|removePath|chmodPath')
find(r'^require$|^require\(|libjsapi_bridge|jqutil')
find(r'P51|ALMOND')
