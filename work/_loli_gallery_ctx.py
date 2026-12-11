import re
p = r'E:\A CODING\LoliCVi\.analysis\8001687764241362.0_5_63\index.js.bin'
b = open(p,'rb').read()
asc = re.findall(rb'[\x20-\x7e]{4,}', b)
strs = [s.decode('latin1') for s in asc]
u16 = re.findall(rb'(?:[\x20-\x7e]\x00){3,}', b)
u16s = [s.decode('utf-16le') for s in u16]
allruns = []
for t in strs: allruns.append(('A', t))
for t in u16s: allruns.append(('U', t))
# find runs around gallery-related keywords
keys = ['gallery','相册','图库','Pictures','Favorite','readdir','listFiles','fsAction','file://','/userdisk','ensureAlbumDir','localImage','imageViewer','guessImageExt','normalizeDownloadUrl','buildSavedImageFileName','openGallery','asset://','src','thumb','.jpg','.png','Screenshots','file:///']
for i,(kind,t) in enumerate(allruns):
    if any(k.lower() in t.lower() for k in keys):
        lo=max(0,i-3); hi=min(len(allruns),i+4)
        print('\n--- idx %d (%s) ---' % (i,kind))
        for j in range(lo,hi):
            mk,mt=allruns[j]
            mark = '>>' if j==i else '  '
            print('%s %s| %s' % (mark, mk, mt[:220]))
