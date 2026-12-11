import re, glob, os
base = r'E:\A CODING\LoliCVi\.analysis\8001687764241362.0_5_63'
keys = ('gallery','相册','图库','Pictures','Favorite','readdir','listFiles','fsAction','file://','/userdisk','img-src','image','thumbnail','thumb','.jpg','.png','files.vue','gallery.vue','图片','本地','dir','scan','preview','selFile','imgList','fileList','photo','相册','媒体','media')
for p in sorted(glob.glob(base + r'\*.js.bin')):
    b = open(p,'rb').read()
    # ascii runs
    asc = re.findall(rb'[\x20-\x7e]{4,}', b)
    hits = []
    for s in asc:
        t = s.decode('latin1')
        for k in keys:
            if k.lower() in t.lower():
                hits.append(t[:200]); break
    # utf16le runs
    u16 = re.findall(rb'(?:[\x20-\x7e]\x00){3,}', b)
    u16h = []
    for s in u16:
        t = s.decode('utf-16le')
        for k in keys:
            if k.lower() in t.lower():
                u16h.append(t[:100]); break
    print('\n===== %s (%d B) ascii-hits=%d u16hits=%d' % (os.path.basename(p), len(b), len(set(hits)), len(set(u16h))))
    for t in list(dict.fromkeys(hits))[:40]:
        print('  A|', t)
    for t in list(dict.fromkeys(u16h))[:20]:
        print('  U|', t)
