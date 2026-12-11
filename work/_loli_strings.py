import re, sys
p = r'E:\A CODING\LoliCVi\work\loli_ref\loli_app.js.bin'
b = open(p,'rb').read()
print('size', len(b))
# ASCII runs
asc = re.findall(rb'[\x20-\x7e]{5,}', b)
keys = ('相册','图库','图片','gallery','album','Pictures','Favorite','userdisk','image','src','readdir','listFiles','file://','local','/userdisk','thumbnail','thumb','.jpg','.png','filePath','scan','media','video','Files','fsAction')
hits = {}
for s in asc:
    t = s.decode('latin1')
    for k in keys:
        if k.lower() in t.lower():
            hits.setdefault(k, [])
            if len(hits[k]) < 12 and t not in hits[k]:
                hits[k].append(t[:160])
for k in keys:
    if hits.get(k):
        print('\n###', k)
        for t in hits[k]:
            print('  ', t)
