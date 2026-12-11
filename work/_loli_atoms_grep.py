import json, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
atoms = json.load(open(r'E:\A CODING\LoliCVi\.analysis\atoms.json', encoding='utf-8'))
idx = atoms['index.js.bin']
keys = ['file://','Pictures','Screenshots','userdisk','相册','图库','图片','.jpg','.png','.jpeg','.webp','readdir','listFiles','fsAction','ensureAlbumDir','stripFilePrefix','guessImageExt','buildSavedImageFileName','imageToDataUrl','base64','gallery','Gallery','thumb','缩略','scan','album','Album','local','src','asset://','rm ','cp ','mkdir','ls ','-t','stat','find ']
print('total atoms', len(idx))
for i,a in enumerate(idx):
    if any(k in a for k in keys):
        print('[%4d] %s' % (i, a[:160].replace('\n','\\n')))
